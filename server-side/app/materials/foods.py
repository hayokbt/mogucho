"""文科省の更新済み八訂増補2023 Excelから19成分を取り込む。"""
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import unicodedata

from openpyxl import load_workbook

from app.materials.sources import checked_source, record_source

# 成分識別子で選ぶ。アミノ酸組成たんぱく/利用可能炭水化物等と混同しない。
NUTRIENT_CODES = {
    "energy_kcal": "ENERC_KCAL", "protein_g": "PROT-", "fat_g": "FAT-",
    "carbohydrate_g": "CHOCDF-", "fiber_g": "FIB-", "salt_equivalent_g": "NACL_EQ",
    "calcium_mg": "CA", "iron_mg": "FE", "potassium_mg": "K", "magnesium_mg": "MG",
    "zinc_mg": "ZN", "vitamin_a_ug": "VITA_RAE", "vitamin_b1_mg": "THIA",
    "vitamin_b2_mg": "RIBF", "vitamin_b6_mg": "VITB6A", "vitamin_b12_ug": "VITB12",
    "vitamin_c_mg": "VITC", "vitamin_d_ug": "VITD", "vitamin_e_mg": "TOCPHA",
}


def parse_component(raw) -> tuple[float | None, dict]:
    token = unicodedata.normalize("NFKC", str(raw if raw is not None else "")).strip()
    flags = {"raw": token}
    if token.endswith("†"):
        flags["annotation"] = "†"
        token = token[:-1].strip()
    if token in {"", "-", "－", "—"}:
        return None, {**flags, "missing": True}
    estimated = token.startswith("(") and token.endswith(")")
    if estimated:
        token = token[1:-1].strip()
        flags["estimated"] = True
    if token == "Tr":
        return 0.0, {**flags, "trace": True}
    if not re.fullmatch(r"\d+(?:\.\d+)?", token):
        raise ValueError(f"未対応の成分値: {raw!r}")
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"有限値ではありません: {raw!r}")
    return value, flags


def cooking_state(food_name: str) -> str:
    tokens = food_name.replace("　", " ").split()
    for state in ("生", "ゆで", "焼き", "蒸し", "水煮", "油いため", "いり", "電子レンジ調理"):
        if state in tokens:
            return state
    if "水稲めし" in food_name:
        return "炊飯"
    return "加工品等（食品名参照）"


@dataclass(frozen=True)
class FoodRow:
    food: dict
    nutrition: dict


def read_foods(path: Path) -> list[FoodRow]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["表全体"]
        rows = sheet.iter_rows(values_only=True)
        header = None
        for _, row in zip(range(20), rows):
            if "ENERC_KCAL" in row:
                header = {str(value).strip(): index for index, value in enumerate(row) if value}
                break
        if header is None or not set(NUTRIENT_CODES.values()) <= header.keys():
            raise ValueError("食品成分表の成分識別子が揃っていません")
        result = []
        seen = set()
        for row in rows:
            code = row[1]
            if code is None:
                continue
            if not isinstance(code, str) or not re.fullmatch(r"\d{5}", code) or code in seen:
                raise ValueError(f"不正/重複した食品番号: {code!r}")
            if not isinstance(row[0], str) or row[0] != code[:2] or not row[3]:
                raise ValueError(f"食品群/食品名が不正です: {code}")
            seen.add(code)
            values, flags = {}, {}
            for name, identifier in NUTRIENT_CODES.items():
                try:
                    values[name], flags[name] = parse_component(row[header[identifier]])
                except ValueError as error:
                    raise ValueError(f"食品{code} / {name}: {error}") from error
            refuse, _ = parse_component(row[header["REFUSE"]])
            if refuse is not None and not 0 <= refuse <= 100:
                raise ValueError(f"廃棄率が不正です: {code}")
            result.append(FoodRow({
                "food_code": code, "food_group_code": row[0], "food_name": row[3],
                "cooking_state": cooking_state(row[3]), "refuse_percent": refuse,
                "remarks": row[61] or None,
            }, {"food_code": code, **values, "value_flags_json": json.dumps(flags, ensure_ascii=False)}))
        if not result:
            raise ValueError("食品データがありません")
        return result
    finally:
        workbook.close()


def upsert_rows(connection, table: str, rows: list[dict]) -> None:
    """内部の固定テーブル/列だけを渡す。REPLACEによるFK削除を避ける。"""
    if not rows:
        return
    columns = tuple(rows[0])
    assignments = ", ".join(f'"{c}"=excluded."{c}"' for c in columns[1:])
    query = (f'INSERT INTO "{table}" ({", ".join(columns)}) '
             f'VALUES ({", ".join("?" for _ in columns)}) '
             f'ON CONFLICT("{columns[0]}") DO UPDATE SET {assignments}')
    connection.executemany(query, [tuple(row[c] for c in columns) for row in rows])


def verify_errata(foods: list[FoodRow], path: Path) -> int:
    """採用する19成分の訂正値を更新済み本表と照合する。値は書き換えない。"""
    by_code = {row.food["food_code"]: row for row in foods}
    names = {"エネルギーkcal": "energy_kcal", "レチノール活性当量": "vitamin_a_ug",
             "食物繊維総量": "fiber_g", "炭水化物": "carbohydrate_g"}
    checked = 0

    def check(code, name, raw):
        nonlocal checked
        expected, flags = parse_component(raw)
        actual = by_code[code].nutrition
        actual_flags = json.loads(actual["value_flags_json"])[name]
        if (expected != actual[name] or any(
                flags.get(flag, False) != actual_flags.get(flag, False)
                for flag in ("trace", "estimated", "missing"))):
            raise ValueError(f"正誤表の訂正値と不一致: {code}/{name}")
        checked += 1

    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        for row in workbook["本表第2章"].iter_rows(min_row=5, values_only=True):
            label = re.sub(r"\s", "", str(row[5]))
            if label in names:
                check(row[2], names[label], row[7])
        rows = list(workbook["本表"].iter_rows(values_only=True))
        header = {str(value).strip(): index for index, value in enumerate(rows[11]) if value}
        for row in rows[12:]:
            if row[0] == "正":
                for name, identifier in NUTRIENT_CODES.items():
                    check(row[2], name, row[header[identifier]])
        if checked < 95:
            raise ValueError("正誤表の照合対象が不足しています")
        return checked
    finally:
        workbook.close()


def import_foods(connection, source_dir: Path) -> int:
    path, source = checked_source(source_dir, "mext-foods")
    errata_path, errata = checked_source(source_dir, "mext-errata")
    foods = read_foods(path)
    if len(foods) != 2538:
        raise ValueError("固定した公式版の食品件数と異なります")
    verified = verify_errata(foods, errata_path)
    upsert_rows(connection, "foods", [row.food for row in foods])
    upsert_rows(connection, "food_nutrition", [row.nutrition for row in foods])
    # 価格だけでなく成分の更新でも、C06が再計算するまでは推薦に使わない。
    connection.execute("UPDATE recipes SET is_active=0")
    record_source(connection, "mext-foods", source, remarks=f"更新済み本表、19成分関連の訂正{verified}値を照合。再適用なし")
    record_source(connection, "mext-errata", errata)
    return len(foods)
