"""公式ファイルの再配布やネット接続なしで、取込の制約を合成Excelで検証する。"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from openpyxl import Workbook, load_workbook
import pytest
from pydantic import ValidationError

from app.database.connection import TABLES, database_connection, transaction
from app.database.initialization import initialize_database
from app.materials.catalog import import_catalog, read_catalog, validate_ml_labels
from app.materials.foods import NUTRIENT_CODES, parse_component, read_foods, verify_errata
from app.materials.importing import import_food_database, import_material_database
from app.materials import sources


@pytest.mark.parametrize("raw,value,extra", [
    ("0", 0.0, {}), (12.3, 12.3, {}), ("Tr", 0.0, {"trace": True}),
    ("(Tr)", 0.0, {"trace": True, "estimated": True}),
    ("（0.20）", .2, {"estimated": True}), ("(0)", 0.0, {"estimated": True}),
    ("-", None, {"missing": True}), (None, None, {"missing": True}),
    (" ", None, {"missing": True}), ("14.0†", 14.0, {"annotation": "†"}),
])
def test_component_markers_preserve_zero_null_estimated_trace_and_annotation(raw, value, extra):
    number, flags = parse_component(raw)
    assert number == value and "raw" in flags
    assert all(flags[key] == v for key, v in extra.items())


@pytest.mark.parametrize("raw", ["abc", "NaN", "Infinity", -1, "1,200", "1*", "(broken"])
def test_unknown_component_formats_fail_instead_of_silently_becoming_zero(raw):
    with pytest.raises(ValueError):
        parse_component(raw)


def test_checked_catalog_matches_all_55_actual_ml_labels_and_indices():
    catalog = read_catalog()
    validate_ml_labels(catalog, Path(__file__).resolve().parents[2] / "ml/labels/ingredients_v1.csv")
    assert len(catalog.ingredients) == 55
    assert sum(item.food_code is not None for item in catalog.ingredients) == 55
    assert all(item.notes for item in catalog.ingredients)
    assert sum(bool(item.components) for item in catalog.ingredients) == 7


def test_exported_model_label_json_detects_changed_ids_duplicates_and_order(tmp_path):
    catalog = read_catalog()
    data = {"ingredients": [{"index": item.index, "ingredient_id": item.ingredient_id}
                            for item in reversed(catalog.ingredients)]}
    path = tmp_path / "ingredient_labels.json"
    path.write_text(json.dumps(data))
    validate_ml_labels(catalog, path)
    data["ingredients"][0]["ingredient_id"] = "food_001"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        validate_ml_labels(catalog, path)


@pytest.fixture
def workbook_sources(tmp_path, monkeypatch):
    """食品名/IDは採用表と同じ、成分はすべて試験用の合成値。"""
    folder = tmp_path / "sources";folder.mkdir()
    catalog = read_catalog()
    codes = {row.food_code: (row.expected_food_name, 0.0) for row in catalog.ingredients if row.food_code and not row.components}
    for item in catalog.ingredients:
        for component in item.components:
            codes[component.food_code] = (component.expected_food_name, 0.0)
    from app.recipes.catalog import read_recipe_catalog
    for item in read_recipe_catalog().materials:
        codes[item.food_code] = (item.expected_food_name, 0.0)
    for index in range(2538-len(codes)):
        codes[f"{90000+index}"] = ("試験用食品", 0.0)
    header = [None]*65;header[3] = "成分識別子";header[4] = "REFUSE"
    for index, identifier in enumerate(NUTRIENT_CODES.values(), 8):header[index] = identifier
    workbook = Workbook();sheet = workbook.active;sheet.title = "表全体"
    for _ in range(11):sheet.append([None])
    sheet.append(header)
    food_rows = []
    for code, (name, refuse) in codes.items():
        row = [None]*65;row[:5] = [code[:2], code, "0001", name, refuse]
        for index in range(8, 27):row[index] = 10.0
        row[61] = "試験用の合成成分値"
        sheet.append(row);food_rows.append(row)
    food_path = folder / "foods.xlsx";workbook.save(food_path)
    # 5全行訂正を照合（5*19=95値）。同じ成分値を二重に増減しないことも検証。
    workbook = Workbook();chapter = workbook.active;chapter.title = "本表第2章"
    chapter.append([None]);chapter.append([None]);chapter.append([None]);chapter.append([None])
    full = workbook.create_sheet("本表")
    for _ in range(11):full.append([None])
    full.append([None]+header)
    for row in food_rows[:5]:full.append(["正"]+row)
    errata_path = folder / "errata.xlsx";workbook.save(errata_path)
    paths = {"mext-foods": food_path, "mext-errata": errata_path}
    manifest = {key: {"filename": path.name, "name": "試験資料", "version": "fixture", "url": "https://example.test/fixture",
                      "license": "合成データ", "checked_on": "2026-12-15", "processing": "試験専用",
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} for key, path in paths.items()}
    monkeypatch.setattr(sources, "source_manifest", lambda: manifest)
    return folder, manifest


def snapshot(path):
    with database_connection(path) as connection:
        return {table: [tuple(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY 1')]
                for table in TABLES}


def test_full_offline_import_is_repeatable_without_price_sources(tmp_path, workbook_sources):
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path)
    assert import_food_database(path, folder) == {"foods": 2538}
    result = import_material_database(path)
    assert (result["ingredients"], result["mapped"]) == (55, 55)
    assert all(not any("price" in key for key in row) for row in result["coverage"])
    with database_connection(path, read_only=False) as connection, transaction(connection):
        assert connection.execute("SELECT food_code FROM foods WHERE food_code='01088'").fetchone()[0] == "01088"
        assert connection.execute("SELECT COUNT(*) FROM dataset_metadata").fetchone()[0] == 3
        connection.execute("INSERT INTO recipes VALUES('related','合成料理',100,'https://example.test',1,0,0)")
        connection.execute("INSERT INTO recipe_ingredients VALUES('related','white_rice',100)")
        connection.execute("INSERT INTO ingredients(ingredient_id,name_en,name_ja) VALUES('custom','custom','独自材料')")
    assert import_material_database(path)["ingredients"] == 55
    with database_connection(path) as connection:
        assert connection.execute("SELECT is_active FROM recipes WHERE recipe_id='related'").fetchone()[0] == 0
        assert connection.execute("SELECT name_ja FROM ingredients WHERE ingredient_id='custom'").fetchone()[0] == "独自材料"
    server_root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, str(server_root / "scripts/calculate_materials.py"),
                             "--db", str(path), "--prediction", str(server_root / "examples/material_prediction.json")],
                             cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    response = json.loads(result.stdout)
    assert response["nutrition_status"] == "partial" and "price_status" not in response
    assert response["model_version"] == "fixture-not-inference" and response["unidentified_weight_g"] == 20.0


def test_food_parser_and_errata_validation_preserve_source_markers(workbook_sources):
    folder, _ = workbook_sources
    path = folder / "foods.xlsx"
    workbook = load_workbook(path);sheet = workbook["表全体"]
    sheet.cell(13, 9, "(Tr)");workbook.save(path)
    rows = read_foods(path)
    assert rows[0].nutrition["energy_kcal"] == 0.0
    flags = json.loads(rows[0].nutrition["value_flags_json"])["energy_kcal"]
    assert flags["trace"] and flags["estimated"] and flags["raw"] == "(Tr)"
    with pytest.raises(ValueError, match="正誤表"):
        verify_errata(rows, folder / "errata.xlsx")


def test_hash_change_rejected_before_any_write(tmp_path, workbook_sources):
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path)
    before = snapshot(path)
    with (folder / "foods.xlsx").open("ab") as stream:stream.write(b"tamper")
    with pytest.raises(ValueError, match="SHA-256"):
        import_food_database(path, folder)
    assert snapshot(path) == before


def test_material_failure_rolls_back_catalog_metadata_and_recipe_state(tmp_path, workbook_sources):
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path)
    import_food_database(path, folder);import_material_database(path)
    with database_connection(path, read_only=False) as connection, transaction(connection):
        connection.execute("INSERT INTO recipes VALUES('related','合成料理',100,'https://example.test',1,0,0)")
        connection.execute("INSERT INTO recipe_ingredients VALUES('related','white_rice',100)")
        connection.execute("UPDATE ingredients SET name_ja='元の表示名' WHERE ingredient_id='white_rice'")
        connection.execute("UPDATE foods SET food_name='不一致' WHERE food_code='01088'")
    before = snapshot(path)
    with pytest.raises(ValueError, match="食品番号/食品名"):
        import_material_database(path)
    assert snapshot(path) == before


def test_unmatched_food_name_fails_instead_of_guessing(tmp_path, workbook_sources):
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path);import_food_database(path, folder)
    with database_connection(path, read_only=False) as connection:
        connection.execute("UPDATE foods SET food_name='違う食品'");connection.commit()
        with pytest.raises(ValueError, match="食品番号/食品名"), transaction(connection):
            import_catalog(connection, read_catalog())
        assert connection.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0] == 0


def test_download_validates_existing_files_and_refuses_changed_source(workbook_sources, monkeypatch):
    folder, manifest = workbook_sources
    def unexpected_download(*args, **kwargs):
        raise AssertionError("取得済みの検証でネットへ接続しない")
    monkeypatch.setattr(sources.urllib.request, "urlopen", unexpected_download)
    assert set(sources.download_sources(folder)) == {row["filename"] for row in manifest.values()}
    (folder / "foods.xlsx").write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        sources.download_sources(folder)
    assert (folder / "foods.xlsx").read_bytes() == b"changed"


def test_standard_eleven_recipes_need_only_nutrition_sources(tmp_path, workbook_sources):
    from app.recipes.catalog import read_recipe_catalog
    from app.recipes.rebuild import rebuild_recipe_database
    from app.services.recipes import get_recipe_detail
    folder, _ = workbook_sources
    path = tmp_path / 'standard.db';initialize_database(path)
    import_food_database(path, folder);import_material_database(path)
    report = rebuild_recipe_database(path)
    assert report['recipes'] == report['active'] == 11
    with database_connection(path) as connection:
        assert connection.execute('SELECT COUNT(*) FROM ingredients').fetchone()[0] == 71
        assert connection.execute('SELECT COUNT(*) FROM ingredient_food_mappings').fetchone()[0] == 71
        assert connection.execute('PRAGMA foreign_key_check').fetchone() is None
    for recipe in read_recipe_catalog().recipes:
        detail = get_recipe_detail(path, recipe.recipe_id)
        assert str(detail.recipe_url) == str(recipe.recipe_url)
        assert detail.serving_weight_g == recipe.serving_weight_g
        assert detail.nutrition.energy_kcal == pytest.approx(sum(i.weight_g for i in recipe.ingredients) / 10)
    assert rebuild_recipe_database(path)['active'] == 11
