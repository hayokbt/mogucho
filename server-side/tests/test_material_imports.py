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
from app.materials.household import read_household_quotes
from app.materials.price_catalog import QuoteOption, read_price_book
from app.materials.household import RESULT_CODES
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
    assert sum(item.food_code is not None for item in catalog.ingredients) == 45
    assert all(item.notes for item in catalog.ingredients)
    assert {row.ingredient_id for row in catalog.ingredients if row.food_code is None} == {
        "fish", "cheese_pizza", "caesar_salad", "mixed_greens", "roasted_potatoes",
        "pizza", "wheat_berry", "yam", "quinoa", "millet"}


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


def test_price_unit_and_coefficient_validation():
    good = read_price_book().purchase_materials[0].quotes[0].model_dump()
    for changes in ({"unit_quantity": 0.0}, {"unit_quantity": 100.0},
                    {"unit_type": "piece", "unit_weight_g": None}):
        with pytest.raises(ValidationError):
            QuoteOption.model_validate(good | changes)
    piece = good | {"quote_unit": "1パック･10個", "unit_type": "piece", "unit_quantity": 10.0, "unit_weight_g": 60.0}
    assert QuoteOption.model_validate(piece).unit_quantity == 10


@pytest.fixture
def workbook_sources(tmp_path, monkeypatch):
    """食品名/IDは採用表と同じ、成分と価格はすべて試験用の合成値。"""
    folder = tmp_path / "sources";folder.mkdir()
    catalog, book = read_catalog(), read_price_book()
    codes = {row.food_code: (row.expected_food_name, 0.0) for row in catalog.ingredients if row.food_code}
    for spec in book.purchase_materials:
        name = codes.get(spec.purchase_food_code, ("購入食品・合成", 0))[0]
        codes[spec.purchase_food_code] = (name, (1-spec.edible_ratio)*100)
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
    workbook = Workbook();sheet = workbook.active;sheet.title = "B001-1"
    for _ in range(9):sheet.append([None])
    sheet.append([None]*15+[book.region_code]);sheet.append([None]*15+[book.region])
    options = {(option.source_id, option.quote_code): option for p in book.purchase_materials for option in p.quotes}
    for index, spec in enumerate(options.values()):
        if spec.source_id != "retail-prices":
            continue
        row = [None]*16;row[8] = book.period_label;row[9] = spec.quote_code
        row[10] = spec.expected_name;row[11] = spec.quote_unit;row[13] = "円"
        row[15] = "..." if spec.quote_code in {"1561", "1563"} else index*100
        sheet.append(row)
    price_path = folder / "prices.xlsx";workbook.save(price_path)
    workbook = Workbook();sheet = workbook.active;sheet.title = "二人・全国，地方等"
    for _ in range(6):sheet.append([None])
    sheet.append([None]*7+[book.period_label]);sheet.append([None]*7+["二人以上の世帯"])
    sheet.append([None]*16+["全国・平均価格"]);sheet.append([None])
    family_options = {q.quote_code: q for q in options.values() if q.source_id == "household-prices"}
    family_rows = [(code, q.expected_name, 12.34 if code == "309" else 56.78) for code, q in family_options.items()]
    family_rows.append(("332", "ドレッシング", 1.23))
    for code, name, value in family_rows:
        row = [None]*17;row[10] = RESULT_CODES.get(code, code);row[11] = name;row[14] = 123;row[15] = 999;row[16] = value
        sheet.append(row)
    household_path = folder / "household.xlsx";workbook.save(household_path)
    workbook = Workbook();sheet = workbook.active;sheet.title = "2消費支出"
    for code, name, _ in family_rows:
        unit = "mL" if code == "332" else "kg" if family_options[code].quote_unit == "100000g" else "g"
        row = [None]*20;row[0] = code;row[6] = name;row[8] = f"1{unit}";row[9] = f"({1 if unit == 'kg' else 100}{unit})"
        sheet.append(row)
    classification_path = folder / "classification.xlsx";workbook.save(classification_path)
    guide_path = folder / "guide.pdf";guide_path.write_bytes(b"fixture only")
    paths = {"mext-foods": food_path, "mext-errata": errata_path,
             "retail-prices": price_path, "mext-guide": guide_path,
             "household-prices": household_path, "household-classification": classification_path}
    manifest = {key: {"filename": path.name, "name": "試験資料", "version": "fixture", "url": "https://example.test/fixture",
                      "license": "合成データ", "checked_on": "2026-12-15", "processing": "試験専用",
                      "sha256": hashlib.sha256(path.read_bytes()).hexdigest()} for key, path in paths.items()}
    monkeypatch.setattr(sources, "source_manifest", lambda: manifest)
    return folder, manifest


def snapshot(path):
    with database_connection(path) as connection:
        return {table: [tuple(row) for row in connection.execute(f'SELECT * FROM "{table}" ORDER BY 1')]
                for table in TABLES}


def test_full_offline_import_is_repeatable_preserves_ids_metadata_and_zero_prices(tmp_path, workbook_sources):
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path)
    assert import_food_database(path, folder) == {"foods": 2538}
    result = import_material_database(path, folder)
    assert (result["ingredients"], result["mapped"], result["priced"]) == (55, 45, 44)
    assert result["fully_priced"] == 43 and result["partial_prices"] == 1
    pending = next(row for row in result["coverage"] if row["ingredient_id"] == "wheat_berry")
    assert pending["purchase_material_id"] == "wheat_grain_raw"
    assert pending["processing_path"] == ["wheat_berry_cooked"]
    assert pending["price_deferred_kind"] == "conversion"
    assert any(row["price_yen"] == 0 for row in result["coverage"])
    assert all(row["price_missing_reason"] for row in result["coverage"] if row["price_yen"] is None)
    with database_connection(path, read_only=False) as connection:
        assert connection.execute("SELECT food_code FROM foods WHERE food_code='01088'").fetchone()[0] == "01088"
        assert connection.execute("SELECT COUNT(*) FROM dataset_metadata").fetchone()[0] == 8
        assert connection.execute("SELECT price_checked_at FROM ingredient_prices LIMIT 1").fetchone()[0] > 1_000_000_000_000
        price = connection.execute("SELECT * FROM ingredient_prices WHERE ingredient_id='watermelon'").fetchone()
        assert price["price_yen"] == 1234 and price["unit_quantity"] == 10000
        assert json.loads(price["remarks"])["source_id"] == "household-prices"
        assert connection.execute("SELECT COUNT(*) FROM ingredients WHERE is_model_supported=1").fetchone()[0] == 55
        assert connection.execute("SELECT COUNT(*) FROM ingredients WHERE source_dataset='server-pricing'").fetchone()[0] == 79
        assert connection.execute("SELECT COUNT(*) FROM ingredient_food_mappings WHERE ingredient_id='fish'").fetchone()[0] == 0
        assert connection.execute("SELECT price_yen FROM ingredient_prices WHERE ingredient_id='fish'").fetchone()[0] is not None
        assert connection.execute("SELECT price_yen FROM ingredient_prices WHERE ingredient_id='price:wheat_grain_raw'").fetchone()[0] is not None
        assert connection.execute("SELECT price_yen FROM ingredient_prices WHERE ingredient_id='wheat_berry'").fetchone() is None
        with transaction(connection):
            connection.execute("INSERT INTO recipes VALUES('related','合成料理',100,1,'https://example.test',0,1,0,0)")
            connection.execute("INSERT INTO recipe_ingredients VALUES('related','white_rice',100)")
            connection.execute("INSERT INTO ingredients(ingredient_id,name_en,name_ja) VALUES('custom','custom','独自材料')")
            connection.execute("INSERT INTO ingredient_prices VALUES('custom',9,'gram',100,NULL,1,1,'試験',0,NULL)")
    repeated = import_material_database(path, folder)
    assert repeated["ingredients"] == 55 and repeated["priced"] == 44
    with database_connection(path) as connection:
        assert connection.execute("SELECT is_active FROM recipes WHERE recipe_id='related'").fetchone()[0] == 0
        assert connection.execute("SELECT price_yen FROM ingredient_prices WHERE ingredient_id='custom'").fetchone()[0] == 9
    server_root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, str(server_root / "scripts/calculate_materials.py"),
                             "--db", str(path), "--prediction", str(server_root / "examples/material_prediction.json"),
                             "--as-of", "2026-12-15"], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    response = json.loads(result.stdout)
    assert response["nutrition_status"] == response["price_status"] == "partial"
    assert response["model_version"] == "fixture-not-inference"
    assert response["unidentified_weight_g"] == 20.0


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


def test_price_import_failure_rolls_back_catalog_prices_metadata_and_recipe_state(tmp_path, workbook_sources):
    folder, manifest = workbook_sources
    path = tmp_path / "master.db";initialize_database(path)
    import_food_database(path, folder);import_material_database(path, folder)
    with database_connection(path, read_only=False) as connection, transaction(connection):
        connection.execute("INSERT INTO recipes VALUES('related','合成料理',100,1,'https://example.test',0,1,0,0)")
        connection.execute("INSERT INTO recipe_ingredients VALUES('related','white_rice',100)")
        connection.execute("UPDATE ingredients SET name_ja='元の表示名' WHERE ingredient_id='white_rice'")
    before = snapshot(path)
    quote_path = folder / "prices.xlsx";workbook = load_workbook(quote_path)
    workbook["B001-1"].cell(12, 12, "wrong unit");workbook.save(quote_path)
    manifest["retail-prices"]["sha256"] = hashlib.sha256(quote_path.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="購入単位"):
        import_material_database(path, folder)
    assert snapshot(path) == before


def test_unmatched_food_name_fails_instead_of_guessing(tmp_path, workbook_sources):
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path);import_food_database(path, folder)
    with database_connection(path, read_only=False) as connection:
        connection.execute("UPDATE foods SET food_name='違う食品'");connection.commit()
        with pytest.raises(ValueError, match="食品番号/食品名"), transaction(connection):
            import_catalog(connection, read_catalog())
        assert connection.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0] == 0


def test_household_uses_published_average_with_unit_not_monthly_spending(workbook_sources):
    folder, _ = workbook_sources
    quotes = read_household_quotes(folder / "household.xlsx", folder / "classification.xlsx", period_label="2026年10月")
    assert quotes["309"]["value"] == 1234 and quotes["309"]["unit"] == "10000g"
    assert quotes["309"]["monthly_expenditure_yen"] == 123
    assert quotes["309"]["published_average_price_yen"] == "12.34"
    assert "332" not in quotes  # 100mLを根拠なく100gにはしない。


def test_household_zero_purchase_quantity_never_produces_free_price(workbook_sources):
    folder, _ = workbook_sources
    path = folder / "household.xlsx";workbook = load_workbook(path)
    for row in workbook["二人・全国，地方等"].iter_rows(min_row=11):
        if row[10].value == "309":
            row[15].value = 0;row[16].value = 0
    workbook.save(path)
    quotes = read_household_quotes(path, folder / "classification.xlsx", period_label="2026年10月")
    assert "309" not in quotes and "310" in quotes


def test_retail_quote_is_preferred_over_household_average(tmp_path, workbook_sources):
    folder, manifest = workbook_sources
    quote_path = folder / "prices.xlsx";workbook = load_workbook(quote_path)
    sheet = workbook["B001-1"]
    for row in sheet.iter_rows(min_row=12):
        if row[9].value == "1561":row[15].value = 999
    workbook.save(quote_path)
    manifest["retail-prices"]["sha256"] = hashlib.sha256(quote_path.read_bytes()).hexdigest()
    path = tmp_path / "master.db";initialize_database(path);import_food_database(path, folder)
    result = import_material_database(path, folder)
    price = next(row for row in result["coverage"] if row["ingredient_id"] == "watermelon")
    assert price["price_yen"] == 999
    assert json.loads(price["price_details"])["source_id"] == "retail-prices"


def test_download_validates_existing_files_and_refuses_changed_source(workbook_sources, monkeypatch):
    folder, manifest = workbook_sources
    def unexpected_download(*args, **kwargs):
        raise AssertionError("取得済みの検証でネットへ接続しない")
    monkeypatch.setattr(sources.urllib.request, "urlopen", unexpected_download)
    assert set(sources.download_sources(folder)) == {row["filename"] for row in manifest.values()}
    (folder / "guide.pdf").write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        sources.download_sources(folder)
    assert (folder / "guide.pdf").read_bytes() == b"changed"


def test_household_normalizes_spaces_wrapped_names_and_explicit_aggregate_codes(workbook_sources):
    folder, _ = workbook_sources
    path = folder / "classification.xlsx";workbook = load_workbook(path);sheet = workbook["2消費支出"]
    for row in sheet.iter_rows():
        if row[0].value == "222":row[6].value = "鶏　肉"
        if row[0].value == "160":
            row[6].value = "他の穀類の";index = row[0].row+1;break
    sheet.insert_rows(index);sheet.cell(index, 7, "その他");workbook.save(path)
    quotes = read_household_quotes(folder / "household.xlsx", path, period_label="2026年10月")
    assert quotes["222"]["name"] == "鶏肉" and "160" in quotes
    assert quotes["102"]["result_code"] == "1.1.1"
    assert quotes["238"]["result_code"] == "1.4.3"


def test_household_same_code_with_different_food_name_is_not_silently_accepted(workbook_sources):
    folder, _ = workbook_sources
    path = folder / "classification.xlsx";workbook = load_workbook(path)
    for row in workbook["2消費支出"].iter_rows():
        if row[0].value == "222":row[6].value = "豚肉"
    workbook.save(path)
    with pytest.raises(ValueError, match="品目名"):
        read_household_quotes(folder / "household.xlsx", path, period_label="2026年10月")


def test_retired_internal_material_keeps_recipe_fk_but_loses_active_price(tmp_path, workbook_sources, monkeypatch):
    from app.materials import importing
    from app.materials.price_catalog import PriceBook
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path);import_food_database(path, folder);import_material_database(path, folder)
    with database_connection(path, read_only=False) as connection, transaction(connection):
        connection.execute("INSERT INTO recipes VALUES('internal','合成料理',100,1,'https://example.test',0,1,0,0)")
        connection.execute("INSERT INTO recipe_ingredients VALUES('internal','price:wheat_flour_weak',100)")
    data = read_price_book().model_dump(mode="json")
    data["purchase_materials"] = [p for p in data["purchase_materials"] if p["material_id"] != "wheat_flour_weak"]
    changed = PriceBook.model_validate_json(json.dumps(data))
    monkeypatch.setattr(importing, "read_price_book", lambda: changed)
    import_material_database(path, folder)
    with database_connection(path) as connection:
        assert connection.execute("SELECT is_active FROM ingredients WHERE ingredient_id='price:wheat_flour_weak'").fetchone()[0] == 0
        assert connection.execute("SELECT price_yen FROM ingredient_prices WHERE ingredient_id='price:wheat_flour_weak'").fetchone() is None
        assert connection.execute("SELECT is_active FROM recipes WHERE recipe_id='internal'").fetchone()[0] == 0
        assert connection.execute("PRAGMA foreign_key_check").fetchone() is None


def test_internal_material_id_collision_rolls_back_instead_of_overwriting_custom_material(tmp_path, workbook_sources):
    folder, _ = workbook_sources
    path = tmp_path / "master.db";initialize_database(path);import_food_database(path, folder)
    with database_connection(path, read_only=False) as connection, transaction(connection):
        connection.execute("INSERT INTO ingredients(ingredient_id,name_en,name_ja) VALUES('price:wheat_flour_weak','custom','独自材料')")
    before = snapshot(path)
    with pytest.raises(ValueError, match="衝突"):
        import_material_database(path, folder)
    assert snapshot(path) == before
