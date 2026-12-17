"""C09: 等重みの目標距離改善量による決定的な料理組合せ探索。"""
from itertools import combinations
import math
from pathlib import Path
import sqlite3

from app.database.connection import database_connection, validate_database
from app.database.repositories import MasterRepository
from app.schemas.common import Nutrition
from app.schemas.errors import ApiError
from app.schemas.recipes import RecipeDetailResponse, RecipeSummary
from app.schemas.recommendations import (
    RecommendationCandidate, RecommendationRequest, RecommendationResponse,
)
from app.services.recipes import recipe_detail_from_repository

FIELDS = tuple(Nutrition.model_fields)


def recommend(database: Path, request: RecommendationRequest) -> RecommendationResponse:
    # 料理の取得・鮮度確認は同じ読取トランザクション。探索時は接続を保持しない。
    try:
        with database_connection(database) as connection:
            connection.execute("BEGIN")
            validate_database(connection)
            repository = MasterRepository(connection)
            recipes = []
            for recipe in repository.list_active_recipes():
                cache = repository.get_recipe_nutrition(recipe["recipe_id"])
                if cache is None:
                    raise ValueError("料理栄養キャッシュがありません")
                if not any(cache[field] is not None for field in FIELDS):
                    continue
                recipes.append(recipe_detail_from_repository(repository, recipe))
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as error:
        raise ApiError("DATABASE_NOT_READY", "料理データの準備ができていません。再計算を確認してください。") from error
    return rank_combinations(recipes, request)


def rank_combinations(recipes: list[RecipeDetailResponse], request: RecommendationRequest) -> RecommendationResponse:
    partial = set(request.partial_nutrients)
    current = request.current_nutrition.model_dump()
    targets = request.target_nutrition.model_dump()
    limits = {field: value for field, value in request.nutrition_limits.model_dump().items() if value is not None}
    compared = [field for field in FIELDS if field not in partial and current[field] is not None
                and targets[field] is not None and targets[field] > 0]
    if not compared or any(current[field] is None or field in partial for field in limits):
        return RecommendationResponse(recommendations=[])
    required = set(compared) | set(limits)
    eligible = sorted((recipe for recipe in recipes if all(
        getattr(recipe.nutrition, field) is not None for field in required)), key=lambda recipe: recipe.recipe_id)
    best = []
    for count in range(1, request.max_dishes + 1):
        for group in combinations(eligible, count):
            try:
                totals = {}
                for field in FIELDS:
                    values = [getattr(recipe.nutrition, field) for recipe in group]
                    totals[field] = None if None in values else math.fsum(values)
                if any(value is not None and not math.isfinite(value) for value in totals.values()):
                    continue
                if any(current[field] + totals[field] > ceiling for field, ceiling in limits.items()):
                    continue
                improvements = []
                for field in compared:
                    baseline = current[field] / targets[field]
                    after = baseline + totals[field] / targets[field]
                    improvements.append(abs(baseline - 1) - abs(after - 1))
                score = round(math.fsum(improvements) / len(compared), 12)
                if not math.isfinite(score) or score <= 0:
                    continue
            except (OverflowError, ValueError):
                continue
            identifiers = tuple(recipe.recipe_id for recipe in group)
            key = (-score, count, identifiers)
            best.append((key, group, totals))
            best.sort(key=lambda item: item[0])
            del best[request.limit:]
    return RecommendationResponse(recommendations=[
        RecommendationCandidate(rank=rank, score=-key[0],
            recipes=[RecipeSummary(**{field: getattr(recipe, field) for field in RecipeSummary.model_fields})
                     for recipe in group], total_nutrition=Nutrition(**totals))
        for rank, (key, group, totals) in enumerate(best, 1)])
