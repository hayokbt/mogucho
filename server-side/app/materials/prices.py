"""購入材料ごとに統計単価を選び、加工経路をML/内部材料の価格へ展開する。"""
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import load_workbook

from app.materials.catalog import Catalog
from app.materials.foods import upsert_rows
from app.materials.household import normalized_name, read_household_quotes
from app.materials.price_catalog import PriceBook, internal_ingredient_id, read_price_book
from app.materials.sources import checked_source, record_source


def read_retail_quotes(path: Path, book: PriceBook) -> dict:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(workbook["B001-1"].iter_rows(values_only=True))
        region_column = rows[9].index(book.region_code)
        if rows[10][region_column] != book.region:
            raise ValueError("価格データの地域名とコードが一致しません")
        quotes = {}
        for row in rows[11:]:
            if row[9] is None:
                continue
            if row[8] != book.period_label or row[13] != "円":
                raise ValueError("価格データの期間または通貨が一致しません")
            code = str(row[9]).strip()
            if code in quotes:
                raise ValueError(f"重複した価格品目: {code}")
            quotes[code] = {"name": row[10], "unit": row[11], "value": row[region_column]}
        return quotes
    finally:
        workbook.close()


def _select_quotes(connection, book, all_quotes):
    selected, missing = {}, {}
    for purchase in book.purchase_materials:
        food = connection.execute("SELECT refuse_percent FROM foods WHERE food_code=?",
                                  (purchase.purchase_food_code,)).fetchone()
        if food is None or food[0] is None:
            raise ValueError(f"{purchase.material_id}: 購入食品の廃棄率を確認できません")
        if abs(purchase.edible_ratio - (1-food[0]/100)) > 1e-9:
            raise ValueError(f"{purchase.material_id}: 可食部割合が出典の廃棄率と異なります")
        missing[purchase.material_id] = "採用した統計品目・期間に価格がありません"
        for option in purchase.quotes:
            quote = all_quotes[option.source_id].get(option.quote_code)
            if quote is None:
                if option.source_id == "retail-prices":
                    raise ValueError(f"{purchase.material_id}: 小売価格品目が採用表にありません")
                continue  # 家計の数量・重量単位・平均価格を確認できない場合もここに来る。
            if normalized_name(quote["name"]) != normalized_name(option.expected_name):
                raise ValueError(f"{purchase.material_id}: 価格品目名が採用表と異なります")
            if quote["unit"] != option.quote_unit:
                raise ValueError(f"{purchase.material_id}: 購入単位が採用表と異なります")
            value = quote["value"]
            if value in (None, "-", "...", "…"):
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 2_147_483_647 or int(value) != value:
                raise ValueError(f"{purchase.material_id}: 数値として採用できない価格: {value!r}")
            selected[purchase.material_id] = (option, quote)
            missing.pop(purchase.material_id)
            break  # 優先順は材料ごと。胸肉と腿肉などを同じ小売品目へ強制しない。
    return selected, missing


def _price_row(identifier, material_id, note, book, selected, sources):
    path = book.resolve(material_id)
    purchase = path.purchase
    reasons = []
    if path.yield_ratio is None:
        missing = [step.yield_basis for step in path.steps if step.yield_ratio is None]
        reasons.append("加工歩留まり未整備: " + " / ".join(missing))
    if purchase.material_id not in selected:
        reasons.append("購入材料の統計価格未取得: " + purchase.name)
    if reasons:
        return None, " / ".join(reasons)
    option, quote = selected[purchase.material_id]
    source = sources[option.source_id]
    checked_at = int(datetime.combine(date.fromisoformat(source["checked_on"]), datetime.min.time(),
                                      ZoneInfo("Asia/Tokyo")).timestamp() * 1000)
    assumptions = [*purchase.assumptions, option.notes, note]
    for step in path.steps:
        assumptions.extend(step.assumptions)
    omitted = list(dict.fromkeys(c for step in path.steps for c in step.omitted_components))
    region = quote.get("region", book.region)
    details = {"price_catalog_version": book.version, "source_id": option.source_id,
               "region": region, "period_end": book.period_end.isoformat(), "tax": book.tax,
               "quote_code": option.quote_code, "quote_name": quote["name"], "quote_unit": quote["unit"],
               "purchase_food_code": purchase.purchase_food_code, "edible_basis": purchase.edible_basis,
               "yield_basis": " / ".join(step.yield_basis for step in path.steps) or "購入材料を追加加工せず使用（比率1）",
               "assumptions": list(dict.fromkeys(assumptions)), "source_quote": quote,
               "price_material_id": material_id, "purchase_material_id": purchase.material_id,
               "category": purchase.category, "variant": purchase.variant,
               "pricing_state": next((s.name for s in path.steps), purchase.name),
               "processing_path": [s.model_dump() for s in path.steps],
               "cost_complete": not omitted, "omitted_components": omitted}
    return {"ingredient_id": identifier, "price_yen": int(quote["value"]),
            "unit_type": option.unit_type, "unit_quantity": option.unit_quantity,
            "unit_weight_g": option.unit_weight_g, "edible_ratio": purchase.edible_ratio,
            "cooking_yield_ratio": path.yield_ratio,
            "price_source": f'{source["url"]} | {region} | {book.period_label} | {book.tax} | {option.quote_code} {quote["name"]}',
            "price_checked_at": checked_at, "remarks": json.dumps(details, ensure_ascii=False)}, None


def import_prices(connection, source_dir: Path, catalog: Catalog, book: PriceBook) -> dict[str, str]:
    sources, paths = {}, {}
    for source_id in ("retail-prices", "household-prices", "household-classification", "mext-guide"):
        paths[source_id], sources[source_id] = checked_source(source_dir, source_id)
    for source in sources.values():
        if book.period_end > date.fromisoformat(source["checked_on"]):
            raise ValueError("確認日より先の価格期間です")
    all_quotes = {"retail-prices": read_retail_quotes(paths["retail-prices"], book),
                  "household-prices": read_household_quotes(paths["household-prices"], paths["household-classification"],
                                                           period_label=book.period_label)}
    model_ids = {item.ingredient_id for item in catalog.ingredients}
    if {b.ingredient_id for b in book.bindings} != model_ids:
        raise ValueError("価格対応・後続対応にMLの55材料を過不足なく定義してください")
    selected, _ = _select_quotes(connection, book, all_quotes)
    materials = book.purchase_materials + book.processes
    internal_ids = {internal_ingredient_id(m.material_id) for m in materials}
    owned_ids = {r[0] for r in connection.execute("SELECT ingredient_id FROM ingredients WHERE source_dataset='server-pricing'")}
    for identifier in internal_ids:
        row = connection.execute("SELECT source_dataset FROM ingredients WHERE ingredient_id=?", (identifier,)).fetchone()
        if row and identifier not in owned_ids:
            raise ValueError(f"内部材料IDが既存の材料と衝突しています: {identifier}")
    upsert_rows(connection, "ingredients", [{"ingredient_id": internal_ingredient_id(m.material_id),
        "name_en": m.material_id, "name_ja": m.name, "source_dataset": "server-pricing",
        "source_ingredient_id": m.material_id, "is_active": 1, "is_model_supported": 0,
        "remarks": json.dumps(m.model_dump(), ensure_ascii=False)} for m in materials])
    # 料理のFK参照は壊さず、廃止した内部材料を利用不可にする。
    connection.executemany("UPDATE ingredients SET is_active=0 WHERE ingredient_id=?", [(i,) for i in owned_ids-internal_ids])
    rows, missing = [], {}
    for material in materials:
        row, _ = _price_row(internal_ingredient_id(material.material_id), material.material_id,
                            "サーバー内部の購入/加工材料。MLラベルには追加しない", book, selected, sources)
        if row:
            rows.append(row)
    for binding in book.bindings:
        if binding.material_id is None:
            missing[binding.ingredient_id] = f"{binding.deferred_kind}: {binding.notes}"
            continue
        row, reason = _price_row(binding.ingredient_id, binding.material_id, binding.notes, book, selected, sources)
        if row:
            rows.append(row)
        else:
            missing[binding.ingredient_id] = reason
    affected = model_ids | internal_ids | owned_ids
    connection.executemany("DELETE FROM ingredient_prices WHERE ingredient_id=?", [(i,) for i in affected])
    upsert_rows(connection, "ingredient_prices", rows)
    connection.executemany("""UPDATE recipes SET is_active=0 WHERE recipe_id IN
        (SELECT recipe_id FROM recipe_ingredients WHERE ingredient_id=?)""", [(i,) for i in affected])
    for source_id, source in sources.items():
        record_source(connection, source_id, source, remarks=json.dumps({
            "price_book_version": book.version, "registered": sum(row["ingredient_id"] in model_ids and
                json.loads(row["remarks"])["source_id"] == source_id for row in rows), "missing": missing,
        }, ensure_ascii=False))
    record_source(connection, "pricing-catalog", {
        "name": "購入材料・加工経路・ML価格対応", "version": book.version,
        "url": "repository:server-side/seed/materials/prices.json", "license": "本プロジェクトで編集",
        "sha256": hashlib.sha256(book.model_dump_json().encode()).hexdigest(),
        "checked_on": sources["retail-prices"]["checked_on"],
        "processing": "単一材料の加工経路を購入時材料へ逆算。栄養対応から独立。料理配合は後続。",
    }, remarks=json.dumps({"internal_materials": len(internal_ids), "missing": missing}, ensure_ascii=False))
    return missing
