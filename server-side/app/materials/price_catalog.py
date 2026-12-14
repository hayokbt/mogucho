"""ML材料とは別に、購入材料の種類と加工前後の経路を定義する。料理の配合はC06。"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import json
import math
from pathlib import Path
import re
from typing import Literal, Self
import unicodedata

from pydantic import Field, model_validator

from app.materials.catalog import CATALOG_DIR
from app.schemas.common import ContractModel, NonEmptyString


class QuoteOption(ContractModel):
    source_id: Literal["retail-prices", "household-prices"]
    quote_code: NonEmptyString
    expected_name: NonEmptyString
    quote_unit: NonEmptyString
    unit_type: Literal["gram", "piece"] = "gram"
    unit_quantity: float = Field(gt=0)
    unit_weight_g: float | None = Field(default=None, gt=0)
    notes: NonEmptyString

    @model_validator(mode="after")
    def consistent_unit(self) -> Self:
        if self.unit_type == "piece" and self.unit_weight_g is None:
            raise ValueError("pieceには1個の購入重量が必要です")
        unit = unicodedata.normalize("NFKC", self.quote_unit)
        mass = re.search(r"([0-9]+(?:\.[0-9]+)?)(kg|g)$", unit)
        if mass:
            grams = float(mass[1]) * (1000 if mass[2] == "kg" else 1)
            reference = self.unit_quantity * (self.unit_weight_g if self.unit_type == "piece" else 1)
            if abs(grams-reference) > 1e-6:
                raise ValueError("価格出典の重量単位と購入基準重量が一致しません")
        elif self.unit_type == "piece":
            count = re.search(r"([0-9]+)個$", unit)
            if not count or int(count[1]) != self.unit_quantity:
                raise ValueError("価格出典の個数と購入基準数量が一致しません")
        else:
            raise ValueError("価格出典のg換算根拠を確認できません")
        return self


class PurchaseMaterial(ContractModel):
    material_id: NonEmptyString
    name: NonEmptyString
    category: NonEmptyString
    variant: NonEmptyString
    purchase_food_code: NonEmptyString
    edible_ratio: float = Field(gt=0, le=1)
    edible_basis: NonEmptyString
    assumptions: list[NonEmptyString]
    quotes: list[QuoteOption]

    @model_validator(mode="after")
    def unique_options(self) -> Self:
        keys = [(q.source_id, q.quote_code) for q in self.quotes]
        if len(keys) != len(set(keys)):
            raise ValueError("購入材料の価格候補が重複しています")
        return self


class ProcessingStep(ContractModel):
    material_id: NonEmptyString
    name: NonEmptyString
    parent_id: NonEmptyString
    yield_ratio: float | None = Field(gt=0)
    yield_basis: NonEmptyString
    assumptions: list[NonEmptyString]
    omitted_components: list[NonEmptyString] = Field(default_factory=list)


class PriceBinding(ContractModel):
    ingredient_id: NonEmptyString
    material_id: NonEmptyString | None
    notes: NonEmptyString
    deferred_kind: Literal["recipe", "source", "identity"] | None = None

    @model_validator(mode="after")
    def deferred_has_no_material(self) -> Self:
        if (self.material_id is None) != (self.deferred_kind is not None):
            raise ValueError("後続対応に残す材料だけmaterial_id=nullとdeferred_kindを指定してください")
        return self


@dataclass(frozen=True)
class MaterialPath:
    purchase: PurchaseMaterial
    steps: tuple[ProcessingStep, ...]
    yield_ratio: float | None


class PriceBook(ContractModel):
    version: NonEmptyString
    period_end: date
    region: NonEmptyString
    region_code: NonEmptyString
    period_label: NonEmptyString
    tax: Literal["消費税込み"]
    purchase_materials: list[PurchaseMaterial]
    processes: list[ProcessingStep]
    bindings: list[PriceBinding]

    @model_validator(mode="after")
    def validate_graph(self) -> Self:
        ids = [item.material_id for item in self.purchase_materials + self.processes]
        if len(ids) != len(set(ids)):
            raise ValueError("価格材料IDが重複しています")
        if len({b.ingredient_id for b in self.bindings}) != len(self.bindings):
            raise ValueError("ML材料の価格対応が重複しています")
        for identifier in ids + [b.material_id for b in self.bindings if b.material_id]:
            self.resolve(identifier)
        return self

    def resolve(self, material_id: str) -> MaterialPath:
        """子→親をたどり、可食部間の歩留まりを乗算。未知係数を1にしない。"""
        purchases = {p.material_id: p for p in self.purchase_materials}
        processes = {p.material_id: p for p in self.processes}
        steps, seen = [], set()
        current = material_id
        while current not in purchases:
            if current in seen or len(seen) >= 64:
                raise ValueError(f"加工経路が循環または深すぎます: {material_id}")
            seen.add(current)
            if current not in processes:
                raise ValueError(f"加工前材料が見つかりません: {current}")
            step = processes[current]
            steps.append(step)
            current = step.parent_id
        ratio = Decimal(1)
        for step in steps:
            if step.yield_ratio is None:
                return MaterialPath(purchases[current], tuple(steps), None)
            ratio *= Decimal(str(step.yield_ratio))
        result = float(ratio)
        if not math.isfinite(result) or result <= 0:
            raise ValueError(f"累積歩留まりが有限の正値ではありません: {material_id}")
        return MaterialPath(purchases[current], tuple(steps), result)


def read_price_book(path: Path = CATALOG_DIR / "prices.json") -> PriceBook:
    return PriceBook.model_validate_json(path.read_text(encoding="utf-8"))


def internal_ingredient_id(material_id: str) -> str:
    return f"price:{material_id}"
