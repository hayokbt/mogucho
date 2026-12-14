"""家計調査の公表平均価格と公式の平均価格単位を照合する。"""
from decimal import Decimal
import math
from pathlib import Path
import re
import unicodedata

from openpyxl import load_workbook

# 分類表の個別品目と結果表の集約行。名前を推測して別品目へ結び付けない。
RESULT_CODES = {"102": "1.1.1", "230": "1.4.1", "238": "1.4.3"}


def normalized_name(value: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", value))


def read_household_quotes(path: Path, classification: Path, *, period_label: str) -> dict:
    units = {}
    workbook = load_workbook(classification, read_only=True, data_only=True)
    try:
        current = None
        for row in workbook["2消費支出"].iter_rows(values_only=True):
            code = str(row[0]).strip()
            if row[0] is not None:
                current = None
            if row[8] and row[9]:
                result_code = RESULT_CODES.get(code, code)
                if result_code in units:
                    raise ValueError(f"家計調査分類のコードが重複: {result_code}")
                units[result_code] = {"classification_code": code, "name": str(row[6]).strip(),
                                      "quantity_unit": row[8], "average_price_unit": row[9]}
                current = result_code
            elif current and row[6]:
                # 「他の穀類の」「その他」等、印刷上の改行で別行に分かれた名称。
                units[current]["name"] += str(row[6]).strip()
    finally:
        workbook.close()
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(workbook["二人・全国，地方等"].iter_rows(values_only=True))
        if rows[6][7] != period_label or rows[7][7] != "二人以上の世帯":
            raise ValueError("家計調査の期間/世帯区分が一致しません")
        if rows[8][16] != "全国・平均価格":
            raise ValueError("家計調査の平均価格列が一致しません")
        quotes = {}
        for row in rows[10:]:
            code = str(row[10]).strip()
            if code not in units:
                continue
            if normalized_name(str(row[11])) != normalized_name(units[code]["name"]):
                raise ValueError(f"家計調査 {code}: 分類表と結果表の品目名が一致しません")
            unit = unicodedata.normalize("NFKC", units[code]["average_price_unit"]).strip("()")
            match = re.fullmatch(r"(\d+)(kg|g)", unit)
            if not match:
                # mL・個・丁・支出額のみの品目へ密度や個数重量を勝手に付与しない。
                continue
            value = row[16]
            if value in (None, "-", "...", "…"):
                continue
            quantity = row[15]
            if (not isinstance(quantity, (int, float)) or isinstance(quantity, bool)
                    or not math.isfinite(quantity) or quantity <= 0):
                continue  # 購入数量がない集計を無料の食品と解釈しない。
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ValueError(f"家計調査 {code}: 平均価格が数値ではありません")
            average = Decimal(str(value))
            if not average.is_finite() or average < 0:
                raise ValueError(f"家計調査 {code}: 平均価格が不正です")
            # DB価格は整数円。小数2桁を失わず、基準重量/価格を同時に100倍する。
            yen = average * 100
            if yen != yen.to_integral_value():
                raise ValueError(f"家計調査 {code}: 平均価格の精度が採用版と異なります")
            grams = int(match[1]) * (1000 if match[2] == "kg" else 1) * 100
            canonical_code = units[code]["classification_code"]
            if canonical_code in quotes:
                raise ValueError(f"家計調査の品目コードが重複: {code}")
            quotes[canonical_code] = {"name": row[11], "unit": f"{grams}g", "value": int(yen), "region": "全国",
                            "classification_code": canonical_code, "result_code": code,
                            "household_type": "二人以上の世帯", "published_average_price_yen": str(average),
                            "published_average_price_unit": units[code]["average_price_unit"],
                            "monthly_expenditure_yen": row[14], "monthly_quantity": row[15],
                            "monthly_quantity_unit": units[code]["quantity_unit"], "reference_multiplier": 100}
        return quotes
    finally:
        workbook.close()
