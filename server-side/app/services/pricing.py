"""購入形態へ戻して消費材料費を計算する。利用者の実費は扱わない。"""
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP, localcontext
import json
import math
from zoneinfo import ZoneInfo

from app.database.repositories import MasterRepository
from app.services.materials import IngredientPortion, PriceCalculation, unique_warnings, validate_portions

MAX_YEN = 2_147_483_647


def _decimal(value) -> Decimal:
    return Decimal(str(value))


def _rounded_yen(value: Decimal) -> int | None:
    if not value.is_finite() or value < 0 or value >= Decimal(MAX_YEN) + Decimal("0.5"):
        return None
    rounded = int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return rounded if rounded <= MAX_YEN else None


def _valid_price(price: dict) -> bool:
    if price["unit_type"] not in {"gram", "piece"}:
        return False
    numbers = [price[key] for key in ("unit_quantity", "edible_ratio", "cooking_yield_ratio")]
    if price["unit_type"] == "piece":
        numbers.append(price["unit_weight_g"])
    return (all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and n > 0
                for n in numbers) and price["edible_ratio"] <= 1
            and isinstance(price["price_yen"], int) and 0 <= price["price_yen"] <= MAX_YEN)


def calculate_pricing(repository: MasterRepository, portions: list[IngredientPortion], *,
                      unidentified_weight_g: float = 0.0, as_of: date | None = None,
                      max_price_age_days: int = 90) -> PriceCalculation:
    validate_portions(portions, unidentified_weight_g)
    if max_price_age_days < 0:
        raise ValueError("価格経過日数は非負で指定してください")
    as_of = as_of or datetime.now(ZoneInfo("Asia/Tokyo")).date()
    prices = dict.fromkeys(row.ingredient_id for row in portions)
    warnings, costs = [], []
    incomplete, overflow = unidentified_weight_g > 0, False
    if incomplete:
        warnings.append(f"UNIDENTIFIED_WEIGHT: その他{unidentified_weight_g:g}gの価格は計算対象外")
    # 浮動小数点を経由した円丸めを避け、合計前の材料費はDecimalのまま保つ。
    with localcontext() as context:
        context.prec = 40
        for portion in portions:
            identifier, weight = portion.ingredient_id, portion.estimated_weight_g
            if weight == 0:
                continue
            ingredient = repository.get_ingredient(identifier)
            price = repository.get_ingredient_price(identifier)
            if not ingredient or not ingredient["is_active"] or price is None:
                incomplete = True
                warnings.append(f"PRICE_MISSING:{identifier}: 購入価格または有効な材料がありません")
                continue
            if not _valid_price(price):
                incomplete = True
                warnings.append(f"PRICE_INVALID:{identifier}: 購入単位・価格・換算係数が不正です")
                continue
            try:
                details = json.loads(price["remarks"] or "{}")
                if not isinstance(details, dict):
                    details = {}
            except (ValueError, TypeError):
                details = {}
            food = repository.get_food_for_ingredient(identifier)
            mapped_code = details.get("mapped_food_code")
            # 旧形式の状態検査。新形式の価格は加工経路自身に状態を持ち、栄養対応から独立する。
            if mapped_code and (food is None or food["food_code"] != mapped_code):
                incomplete = True
                warnings.append(f"PRICE_STATE_MISMATCH:{identifier}: 価格換算と食品対応の状態が異なります")
                continue
            try:
                price_date = date.fromisoformat(details["period_end"]) if "period_end" in details else datetime.fromtimestamp(
                    price["price_checked_at"] / 1000, ZoneInfo("Asia/Tokyo")).date()
            except (ValueError, TypeError, OverflowError, OSError):
                incomplete = True
                warnings.append(f"PRICE_DATE_INVALID:{identifier}: 価格の時点を確認できません")
                continue
            if price_date > as_of:
                incomplete = True
                warnings.append(f"PRICE_DATE_FUTURE:{identifier}: 計算日より先の価格です")
                continue
            if (as_of - price_date).days > max_price_age_days:
                warnings.append(f"PRICE_STALE:{identifier}: {price_date.isoformat()}時点の参考価格")
            assumptions = details.get("assumptions")
            if isinstance(assumptions, list):
                for assumption in assumptions:
                    warnings.append(f"PRICE_ASSUMPTION:{identifier}: {assumption}")
            if not details.get("edible_basis") or not details.get("yield_basis"):
                warnings.append(f"PRICE_COEFFICIENT_BASIS_MISSING:{identifier}: 係数根拠の確認が必要です")
            if details.get("price_material_id"):
                warnings.append(f"PRICE_MATERIAL_PATH:{identifier}: {details['price_material_id']} → {details['purchase_material_id']}")
            if details.get("cost_complete") is False:
                incomplete = True
                omitted = details.get("omitted_components", [])
                warnings.append(f"PRICE_COMPONENTS_DEFERRED:{identifier}: {','.join(omitted)}")
            purchase_weight = _decimal(weight) / (_decimal(price["edible_ratio"]) * _decimal(price["cooking_yield_ratio"]))
            reference_weight = _decimal(price["unit_quantity"])
            if price["unit_type"] == "piece":
                reference_weight *= _decimal(price["unit_weight_g"])
            cost = purchase_weight / reference_weight * _decimal(price["price_yen"])
            prices[identifier] = _rounded_yen(cost)
            if prices[identifier] is None:
                overflow = True
                warnings.append(f"PRICE_OUT_OF_RANGE:{identifier}: Androidの整数円の範囲を超えます")
            costs.append(cost)
        total = _rounded_yen(sum(costs, Decimal(0))) if costs and not overflow else None
    if costs and total is None:
        warnings.append("PRICE_OUT_OF_RANGE: 合計材料費を整数円で返せません")
    if total is not None and total != sum(value for value in prices.values() if value is not None):
        warnings.append("PRICE_ROUNDING: 合計は丸め前の材料費を合算して四捨五入するため、表示材料費の和と異なります")
    status = "unavailable" if total is None else "partial" if incomplete else "estimated"
    return PriceCalculation(total, status, prices, unique_warnings(warnings))
