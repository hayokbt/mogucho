"""共通マスターの読み取り。業務計算とAPI処理は呼出側で実装する。"""
import sqlite3

from app.database.connection import TABLES


class MasterRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def get_ingredient(self, ingredient_id: str) -> dict | None:
        return self._one("SELECT * FROM ingredients WHERE ingredient_id = ?", ingredient_id)

    def get_food_for_ingredient(self, ingredient_id: str) -> dict | None:
        return self._one("""SELECT f.*, m.mapping_type, m.notes AS mapping_notes
            FROM ingredient_food_mappings m JOIN foods f USING (food_code)
            WHERE m.ingredient_id = ?""", ingredient_id)

    def get_food_nutrition(self, food_code: str) -> dict | None:
        return self._one("SELECT * FROM food_nutrition WHERE food_code = ?", food_code)

    def get_ingredient_price(self, ingredient_id: str) -> dict | None:
        return self._one("SELECT * FROM ingredient_prices WHERE ingredient_id = ?", ingredient_id)

    def get_recipe(self, recipe_id: str) -> dict | None:
        return self._one("SELECT * FROM recipes WHERE recipe_id = ?", recipe_id)

    def get_recipe_nutrition(self, recipe_id: str) -> dict | None:
        return self._one("SELECT * FROM recipe_nutrition WHERE recipe_id = ?", recipe_id)

    def get_recipe_ingredients(self, recipe_id: str) -> list[dict]:
        return [dict(row) for row in self.connection.execute(
            "SELECT * FROM recipe_ingredients WHERE recipe_id = ? ORDER BY ingredient_id", (recipe_id,))]

    def list_active_recipes(self) -> list[dict]:
        return [dict(row) for row in self.connection.execute(
            "SELECT * FROM recipes WHERE is_active = 1 ORDER BY price_yen, recipe_id")]

    def counts(self) -> dict[str, int]:
        return {table: self.connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                for table in TABLES}

    def _one(self, query: str, key: str) -> dict | None:
        row = self.connection.execute(query, (key,)).fetchone()
        return dict(row) if row is not None else None
