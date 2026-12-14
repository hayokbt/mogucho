-- サーバー共通マスター version 1。利用者情報・画像・履歴は保存しない。
CREATE TABLE foods (
    food_code TEXT PRIMARY KEY NOT NULL CHECK (length(trim(food_code)) > 0),
    food_group_code TEXT NOT NULL CHECK (length(trim(food_group_code)) > 0),
    food_name TEXT NOT NULL CHECK (length(trim(food_name)) > 0),
    cooking_state TEXT,
    refuse_percent REAL CHECK (refuse_percent BETWEEN 0 AND 100),
    remarks TEXT
) STRICT;

CREATE TABLE food_nutrition (
    food_code TEXT PRIMARY KEY NOT NULL REFERENCES foods(food_code) ON DELETE CASCADE,
    energy_kcal REAL CHECK (energy_kcal >= 0),
    protein_g REAL CHECK (protein_g >= 0),
    fat_g REAL CHECK (fat_g >= 0),
    carbohydrate_g REAL CHECK (carbohydrate_g >= 0),
    fiber_g REAL CHECK (fiber_g >= 0),
    salt_equivalent_g REAL CHECK (salt_equivalent_g >= 0),
    calcium_mg REAL CHECK (calcium_mg >= 0),
    iron_mg REAL CHECK (iron_mg >= 0),
    potassium_mg REAL CHECK (potassium_mg >= 0),
    magnesium_mg REAL CHECK (magnesium_mg >= 0),
    zinc_mg REAL CHECK (zinc_mg >= 0),
    vitamin_a_ug REAL CHECK (vitamin_a_ug >= 0),
    vitamin_b1_mg REAL CHECK (vitamin_b1_mg >= 0),
    vitamin_b2_mg REAL CHECK (vitamin_b2_mg >= 0),
    vitamin_b6_mg REAL CHECK (vitamin_b6_mg >= 0),
    vitamin_b12_ug REAL CHECK (vitamin_b12_ug >= 0),
    vitamin_c_mg REAL CHECK (vitamin_c_mg >= 0),
    vitamin_d_ug REAL CHECK (vitamin_d_ug >= 0),
    vitamin_e_mg REAL CHECK (vitamin_e_mg >= 0),
    value_flags_json TEXT CHECK (value_flags_json IS NULL OR
        (json_valid(value_flags_json) AND json_type(value_flags_json) = 'object'))
) STRICT;

CREATE TABLE ingredients (
    ingredient_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(ingredient_id)) > 0),
    name_en TEXT NOT NULL CHECK (length(trim(name_en)) > 0),
    name_ja TEXT NOT NULL CHECK (length(trim(name_ja)) > 0),
    source_dataset TEXT,
    source_ingredient_id TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    is_model_supported INTEGER NOT NULL DEFAULT 0 CHECK (is_model_supported IN (0, 1)),
    remarks TEXT
) STRICT;

CREATE TABLE ingredient_food_mappings (
    ingredient_id TEXT PRIMARY KEY NOT NULL REFERENCES ingredients(ingredient_id) ON DELETE CASCADE,
    food_code TEXT NOT NULL REFERENCES foods(food_code) ON DELETE RESTRICT,
    mapping_type TEXT NOT NULL CHECK (mapping_type IN ('direct', 'approximate')),
    notes TEXT,
    updated_at INTEGER NOT NULL CHECK (updated_at >= 0)
) STRICT;
CREATE INDEX idx_mappings_food ON ingredient_food_mappings(food_code);

CREATE TABLE ingredient_prices (
    ingredient_id TEXT PRIMARY KEY NOT NULL REFERENCES ingredients(ingredient_id) ON DELETE CASCADE,
    price_yen INTEGER NOT NULL CHECK (price_yen BETWEEN 0 AND 2147483647),
    unit_type TEXT NOT NULL CHECK (unit_type IN ('gram', 'piece')),
    unit_quantity REAL NOT NULL CHECK (unit_quantity > 0),
    unit_weight_g REAL CHECK (unit_weight_g > 0),
    edible_ratio REAL NOT NULL CHECK (edible_ratio > 0 AND edible_ratio <= 1),
    cooking_yield_ratio REAL NOT NULL CHECK (cooking_yield_ratio > 0),
    price_source TEXT NOT NULL CHECK (length(trim(price_source)) > 0),
    price_checked_at INTEGER NOT NULL CHECK (price_checked_at >= 0),
    remarks TEXT,
    CHECK (unit_type != 'piece' OR unit_weight_g IS NOT NULL)
) STRICT;

CREATE TABLE recipes (
    recipe_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(recipe_id)) > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    serving_weight_g REAL NOT NULL CHECK (serving_weight_g >= 0),
    price_yen INTEGER NOT NULL CHECK (price_yen BETWEEN 0 AND 2147483647),
    recipe_url TEXT NOT NULL CHECK (recipe_url LIKE 'http://%' OR recipe_url LIKE 'https://%'),
    price_checked_at INTEGER CHECK (price_checked_at >= 0),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at INTEGER NOT NULL CHECK (created_at >= 0),
    updated_at INTEGER NOT NULL CHECK (updated_at >= 0)
) STRICT;
CREATE INDEX idx_recipes_active_price ON recipes(is_active, price_yen);

CREATE TABLE recipe_ingredients (
    recipe_id TEXT NOT NULL REFERENCES recipes(recipe_id) ON DELETE CASCADE,
    ingredient_id TEXT NOT NULL REFERENCES ingredients(ingredient_id) ON DELETE RESTRICT,
    weight_g REAL NOT NULL CHECK (weight_g >= 0),
    PRIMARY KEY (recipe_id, ingredient_id)
) STRICT;
CREATE INDEX idx_recipe_ingredients_ingredient ON recipe_ingredients(ingredient_id);

CREATE TABLE recipe_nutrition (
    recipe_id TEXT PRIMARY KEY NOT NULL REFERENCES recipes(recipe_id) ON DELETE CASCADE,
    energy_kcal REAL CHECK (energy_kcal >= 0),
    protein_g REAL CHECK (protein_g >= 0),
    fat_g REAL CHECK (fat_g >= 0),
    carbohydrate_g REAL CHECK (carbohydrate_g >= 0),
    fiber_g REAL CHECK (fiber_g >= 0),
    salt_equivalent_g REAL CHECK (salt_equivalent_g >= 0),
    calcium_mg REAL CHECK (calcium_mg >= 0),
    iron_mg REAL CHECK (iron_mg >= 0),
    potassium_mg REAL CHECK (potassium_mg >= 0),
    magnesium_mg REAL CHECK (magnesium_mg >= 0),
    zinc_mg REAL CHECK (zinc_mg >= 0),
    vitamin_a_ug REAL CHECK (vitamin_a_ug >= 0),
    vitamin_b1_mg REAL CHECK (vitamin_b1_mg >= 0),
    vitamin_b2_mg REAL CHECK (vitamin_b2_mg >= 0),
    vitamin_b6_mg REAL CHECK (vitamin_b6_mg >= 0),
    vitamin_b12_ug REAL CHECK (vitamin_b12_ug >= 0),
    vitamin_c_mg REAL CHECK (vitamin_c_mg >= 0),
    vitamin_d_ug REAL CHECK (vitamin_d_ug >= 0),
    vitamin_e_mg REAL CHECK (vitamin_e_mg >= 0),
    nutrition_source TEXT NOT NULL CHECK (length(trim(nutrition_source)) > 0)
) STRICT;

CREATE TABLE dataset_metadata (
    dataset_id TEXT PRIMARY KEY NOT NULL CHECK (length(trim(dataset_id)) > 0),
    dataset_name TEXT NOT NULL CHECK (length(trim(dataset_name)) > 0),
    version TEXT NOT NULL CHECK (length(trim(version)) > 0),
    source_url TEXT NOT NULL CHECK (length(trim(source_url)) > 0),
    license_info TEXT,
    imported_at INTEGER NOT NULL CHECK (imported_at >= 0),
    remarks TEXT
) STRICT;
