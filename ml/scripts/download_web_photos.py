"""確認用の料理写真（Wikimedia Commons の自由ライセンス写真 42枚）を data/web_photos/ にダウンロードする。

使い方（ml フォルダで）:
  uv run scripts/download_web_photos.py

Nutrition5k と撮り方の違う「ふつうの料理写真」で、モデルを比べるためだけに使う（学習・閾値調整には使わない）。
写真は Git に入れない（data は Git の対象外）。出典とライセンスは data/web_photos/sources.csv に書き出す。
Wikimedia のお願いに従い、標準サイズ（幅960px）の縮小画像を、間をあけて1枚ずつ取る。途中で止まっても、再実行で続きから取る。
"""
import csv
import time
import urllib.error
import urllib.request
from pathlib import Path

PHOTOS = [
    ('web01.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/0/00/-2019-11-12_Streaky_bacon%2C_poached_egg%2C_mushrooms_on_toast%2C_Cromer.JPG/960px--2019-11-12_Streaky_bacon%2C_poached_egg%2C_mushrooms_on_toast%2C_Cromer.JPG', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:-2019-11-12_Streaky_bacon,_poached_egg,_mushrooms_on_toast,_Cromer.JPG'),
    ('web02.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Bacon_egg_sausage_and_beans_at_Starmugs_Cafe_on_Lordship_Lane_Tottenham_London_England_01.jpg/960px-Bacon_egg_sausage_and_beans_at_Starmugs_Cafe_on_Lordship_Lane_Tottenham_London_England_01.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Bacon_egg_sausage_and_beans_at_Starmugs_Cafe_on_Lordship_Lane_Tottenham_London_England_01.jpg'),
    ('web03.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/dc/Bacon_egg_sausage_beans_tomatoes_at_Starmugs_Cafe_on_Lordship_Lane_Tottenham_London_England.jpg/960px-Bacon_egg_sausage_beans_tomatoes_at_Starmugs_Cafe_on_Lordship_Lane_Tottenham_London_England.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Bacon_egg_sausage_beans_tomatoes_at_Starmugs_Cafe_on_Lordship_Lane_Tottenham_London_England.jpg'),
    ('web04.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3b/Beef_curry_rice_003.jpg/960px-Beef_curry_rice_003.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:Beef_curry_rice_003.jpg'),
    ('web05.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a0/Bunter_Salatteller_mit_Rumpsteak_und_Champignons.JPG/960px-Bunter_Salatteller_mit_Rumpsteak_und_Champignons.JPG', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Bunter_Salatteller_mit_Rumpsteak_und_Champignons.JPG'),
    ('web06.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Chicken_cheese_omelette_chips_salad_Enjoy_Cafe_Tottenham_High_Road_Haringey_London_England.jpg/960px-Chicken_cheese_omelette_chips_salad_Enjoy_Cafe_Tottenham_High_Road_Haringey_London_England.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Chicken_cheese_omelette_chips_salad_Enjoy_Cafe_Tottenham_High_Road_Haringey_London_England.jpg'),
    ('web07.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b1/Crispy_chicken_and_rice_at_Highgate_Cricket_Club%2C_Crouch_End%2C_plan_view_focus_1.jpg/960px-Crispy_chicken_and_rice_at_Highgate_Cricket_Club%2C_Crouch_End%2C_plan_view_focus_1.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Crispy_chicken_and_rice_at_Highgate_Cricket_Club,_Crouch_End,_plan_view_focus_1.jpg'),
    ('web08.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/83/DFC_0765_Colorful_stir-fry_with_baby_corn_cashews_and_fresh_greens_garnished_with_an_edible_purple_orchid.jpg/960px-DFC_0765_Colorful_stir-fry_with_baby_corn_cashews_and_fresh_greens_garnished_with_an_edible_purple_orchid.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:DFC_0765_Colorful_stir-fry_with_baby_corn_cashews_and_fresh_greens_garnished_with_an_edible_purple_orchid.jpg'),
    ('web09.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8b/DFC_0804_A_plate_of_steamed_white_rice_topped_with_a_runny_fried_egg_served_alongside_stir-fried_minced_chicken_with_basil_and_sliced_cucumber.jpg/960px-DFC_0804_A_plate_of_steamed_white_rice_topped_with_a_runny_fried_egg_served_alongside_stir-fried_minced_chicken_with_basil_and_sliced_cucumber.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:DFC_0804_A_plate_of_steamed_white_rice_topped_with_a_runny_fried_egg_served_alongside_stir-fried_minced_chicken_with_basil_and_sliced_cucumber.jpg'),
    ('web10.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5a/DFC_2217_Sweet_and_savory_stir-fry_with_colorful_bell_peppers_carrots_onions_and_tender_strips_of_chicken_glazed_in_a_glossy_sauce.jpg/960px-DFC_2217_Sweet_and_savory_stir-fry_with_colorful_bell_peppers_carrots_onions_and_tender_strips_of_chicken_glazed_in_a_glossy_sauce.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:DFC_2217_Sweet_and_savory_stir-fry_with_colorful_bell_peppers_carrots_onions_and_tender_strips_of_chicken_glazed_in_a_glossy_sauce.jpg'),
    ('web11.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b5/DFC_2288_Juicy_grilled_steak_with_creamy_mashed_potatoes_and_a_colorful_garden_salad_served_with_rich_gravy_on_the_side.jpg/960px-DFC_2288_Juicy_grilled_steak_with_creamy_mashed_potatoes_and_a_colorful_garden_salad_served_with_rich_gravy_on_the_side.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:DFC_2288_Juicy_grilled_steak_with_creamy_mashed_potatoes_and_a_colorful_garden_salad_served_with_rich_gravy_on_the_side.jpg'),
    ('web12.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/f2/DFC_5113_Steak_golden_fries_and_fresh_cabbage_salad_with_dipping_sauces_-_a_classic_comfort_meal_in_Pattaya.jpg/960px-DFC_5113_Steak_golden_fries_and_fresh_cabbage_salad_with_dipping_sauces_-_a_classic_comfort_meal_in_Pattaya.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:DFC_5113_Steak_golden_fries_and_fresh_cabbage_salad_with_dipping_sauces_-_a_classic_comfort_meal_in_Pattaya.jpg'),
    ('web13.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/DSCF0412_Seared_salmon_fillet_topped_with_saut%C3%A9ed_shrimp_served_with_creamed_spinach_and_a_side_salad.jpg/960px-DSCF0412_Seared_salmon_fillet_topped_with_saut%C3%A9ed_shrimp_served_with_creamed_spinach_and_a_side_salad.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:DSCF0412_Seared_salmon_fillet_topped_with_saut%C3%A9ed_shrimp_served_with_creamed_spinach_and_a_side_salad.jpg'),
    ('web14.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8c/DZ6_1891_Seared_salmon_in_a_rich_brown_sauce_with_grilled_potatoes_fresh_greens_and_toasted_bread_garnished_with_dill.jpg/960px-DZ6_1891_Seared_salmon_in_a_rich_brown_sauce_with_grilled_potatoes_fresh_greens_and_toasted_bread_garnished_with_dill.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:DZ6_1891_Seared_salmon_in_a_rich_brown_sauce_with_grilled_potatoes_fresh_greens_and_toasted_bread_garnished_with_dill.jpg'),
    ('web15.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e2/Deep-fried_Tofu_Japanese_Curry_Rice_-_MOGUMOGU_2024-07-26.jpg/960px-Deep-fried_Tofu_Japanese_Curry_Rice_-_MOGUMOGU_2024-07-26.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:Deep-fried_Tofu_Japanese_Curry_Rice_-_MOGUMOGU_2024-07-26.jpg'),
    ('web16.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/51/English_breakfast_-_bacon%2C_egg%2C_sausage%2C_beans%2C_mushrooms_and_tomatoes.jpg/960px-English_breakfast_-_bacon%2C_egg%2C_sausage%2C_beans%2C_mushrooms_and_tomatoes.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:English_breakfast_-_bacon,_egg,_sausage,_beans,_mushrooms_and_tomatoes.jpg'),
    ('web17.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/70/Fresh_salad_with_arugula%2C_cabbage_and_tomato_in_a_glass_bowl.jpg/960px-Fresh_salad_with_arugula%2C_cabbage_and_tomato_in_a_glass_bowl.jpg', 'CC BY-SA 3.0', 'https://commons.wikimedia.org/wiki/File:Fresh_salad_with_arugula,_cabbage_and_tomato_in_a_glass_bowl.jpg'),
    ('web18.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e1/Friday_dinner_-_Curry_chicken_with_bell_peppers_and_rice_-_01.jpg/960px-Friday_dinner_-_Curry_chicken_with_bell_peppers_and_rice_-_01.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Friday_dinner_-_Curry_chicken_with_bell_peppers_and_rice_-_01.jpg'),
    ('web19.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/31/Fried_Rice_1_%28Eggs_%26_Vegetables%29.jpg/960px-Fried_Rice_1_%28Eggs_%26_Vegetables%29.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Fried_Rice_1_(Eggs_%26_Vegetables).jpg'),
    ('web20.jpg', 'https://upload.wikimedia.org/wikipedia/commons/1/16/Fruit_plate.jpg', 'CC BY 2.0', 'https://commons.wikimedia.org/wiki/File:Fruit_plate.jpg'),
    ('web21.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/7c/Hotel_breakfast_plate_with_chocolate_chip_muffin%2C_saut%C3%A9ed_corn_and_peas%2C_roasted_potatoes%2C_and_fresh_cut_fruit_in_India_01.jpg/960px-Hotel_breakfast_plate_with_chocolate_chip_muffin%2C_saut%C3%A9ed_corn_and_peas%2C_roasted_potatoes%2C_and_fresh_cut_fruit_in_India_01.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Hotel_breakfast_plate_with_chocolate_chip_muffin,_saut%C3%A9ed_corn_and_peas,_roasted_potatoes,_and_fresh_cut_fruit_in_India_01.jpg'),
    ('web22.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/14/Liat_Portal_for_Foodie_Disorder_-_Crashed_baked_potatoes_with_broccoli_and_herbed_turmeric_rice_topped_with_bolognese_sauce.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Crashed_baked_potatoes_with_broccoli_and_herbed_turmeric_rice_topped_with_bolognese_sauce.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Crashed_baked_potatoes_with_broccoli_and_herbed_turmeric_rice_topped_with_bolognese_sauce.jpg'),
    ('web23.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/18/Liat_Portal_for_Foodie_Disorder_-_Dinosaur_Shaped_Chicken_Nuggets_with_Fresh_Salad.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Dinosaur_Shaped_Chicken_Nuggets_with_Fresh_Salad.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Dinosaur_Shaped_Chicken_Nuggets_with_Fresh_Salad.jpg'),
    ('web24.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/47/Liat_Portal_for_Foodie_Disorder_-_Grilled_chicken_with_rice_and_vegetables.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Grilled_chicken_with_rice_and_vegetables.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Grilled_chicken_with_rice_and_vegetables.jpg'),
    ('web25.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/fd/Liat_Portal_for_Foodie_Disorder_-_Grilled_chicken_with_zucchini_and_root_vegetable_mash.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Grilled_chicken_with_zucchini_and_root_vegetable_mash.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Grilled_chicken_with_zucchini_and_root_vegetable_mash.jpg'),
    ('web26.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b6/Liat_Portal_for_Foodie_Disorder_-_Herb_Omelette_with_Israeli_Salad_and_Orange_Juice.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Herb_Omelette_with_Israeli_Salad_and_Orange_Juice.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Herb_Omelette_with_Israeli_Salad_and_Orange_Juice.jpg'),
    ('web27.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/dd/Liat_Portal_for_Foodie_Disorder_-_Homemade_Steak_Late_Lunch.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Homemade_Steak_Late_Lunch.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Homemade_Steak_Late_Lunch.jpg'),
    ('web28.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c9/Liat_Portal_for_Foodie_Disorder_-_Homemade_chicken_thighs_with_majadra_and_broccoli.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Homemade_chicken_thighs_with_majadra_and_broccoli.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Homemade_chicken_thighs_with_majadra_and_broccoli.jpg'),
    ('web29.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e3/Liat_Portal_for_Foodie_Disorder_-_Homemade_grilled_chicken_thighs_with_rice_and_Israeli_salad.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Homemade_grilled_chicken_thighs_with_rice_and_Israeli_salad.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Homemade_grilled_chicken_thighs_with_rice_and_Israeli_salad.jpg'),
    ('web30.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/3/3d/Liat_Portal_for_Foodie_Disorder_-_Homemade_grilled_salmon_with_butternut_squash.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Homemade_grilled_salmon_with_butternut_squash.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Homemade_grilled_salmon_with_butternut_squash.jpg'),
    ('web31.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/8/8c/Liat_Portal_for_Foodie_Disorder_-_Lamb_Chops_with_Fried_Potatoes_and_Onions.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Lamb_Chops_with_Fried_Potatoes_and_Onions.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Lamb_Chops_with_Fried_Potatoes_and_Onions.jpg'),
    ('web32.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/70/Liat_Portal_for_Foodie_Disorder_-_Mixed_vegetable_salad_with_fresh_herbs.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Mixed_vegetable_salad_with_fresh_herbs.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Mixed_vegetable_salad_with_fresh_herbs.jpg'),
    ('web33.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/6f/Liat_Portal_for_Foodie_Disorder_-_Steak_with_butternut_squash_mash_and_vegetables.jpg/960px-Liat_Portal_for_Foodie_Disorder_-_Steak_with_butternut_squash_mash_and_vegetables.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Liat_Portal_for_Foodie_Disorder_-_Steak_with_butternut_squash_mash_and_vegetables.jpg'),
    ('web34.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/d1/Plates_of_stir-fried_vegetables_in_Din_Tai_Fung.jpg/960px-Plates_of_stir-fried_vegetables_in_Din_Tai_Fung.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Plates_of_stir-fried_vegetables_in_Din_Tai_Fung.jpg'),
    ('web35.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/ed/Poke_Bowl_Kureci_Maso_Zlaty_Klas_2025.jpg/960px-Poke_Bowl_Kureci_Maso_Zlaty_Klas_2025.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:Poke_Bowl_Kureci_Maso_Zlaty_Klas_2025.jpg'),
    ('web36.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e6/Poke_Bowl_Losos_Zlaty_Klas_2025.jpg/960px-Poke_Bowl_Losos_Zlaty_Klas_2025.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:Poke_Bowl_Losos_Zlaty_Klas_2025.jpg'),
    ('web37.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/d2/Salad_and_steak_-_Massachusetts.jpg/960px-Salad_and_steak_-_Massachusetts.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:Salad_and_steak_-_Massachusetts.jpg'),
    ('web38.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/1/1d/Stir-fried_spinach_and_ground_pork%281%29.jpg/960px-Stir-fried_spinach_and_ground_pork%281%29.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:Stir-fried_spinach_and_ground_pork(1).jpg'),
    ('web39.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/54/Tofu_Tempura_Japanese_Curry_Rice_-_MOGUMOGU_2025-04-16.jpg/960px-Tofu_Tempura_Japanese_Curry_Rice_-_MOGUMOGU_2025-04-16.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:Tofu_Tempura_Japanese_Curry_Rice_-_MOGUMOGU_2025-04-16.jpg'),
    ('web40.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e4/%E5%AE%9A%E9%A3%9F_-_traditional_Japanese_set_meal_at_New_Chitose_Airport_%2897%29.jpg/960px-%E5%AE%9A%E9%A3%9F_-_traditional_Japanese_set_meal_at_New_Chitose_Airport_%2897%29.jpg', 'CC BY-SA 4.0', 'https://commons.wikimedia.org/wiki/File:%E5%AE%9A%E9%A3%9F_-_traditional_Japanese_set_meal_at_New_Chitose_Airport_(97).jpg'),
    ('web41.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/5/5b/%E6%97%A5%E5%BC%8F%E5%AE%9A%E9%A3%9F_-_%E7%B4%A0%E5%B9%B4.jpg/960px-%E6%97%A5%E5%BC%8F%E5%AE%9A%E9%A3%9F_-_%E7%B4%A0%E5%B9%B4.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:%E6%97%A5%E5%BC%8F%E5%AE%9A%E9%A3%9F_-_%E7%B4%A0%E5%B9%B4.jpg'),
    ('web42.jpg', 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/46/Kyukyoku_Gyoza_Teishoku.jpg/960px-Kyukyoku_Gyoza_Teishoku.jpg', 'CC0', 'https://commons.wikimedia.org/wiki/File:Kyukyoku_Gyoza_Teishoku.jpg'),
]
HEADERS = {"User-Agent": "FoodModelEval/0.1 (hackathon model evaluation)"}


def main():
    out = Path("data/web_photos")
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "sources.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "license", "source_page"])
        for name, _, lic, page in PHOTOS:
            w.writerow([name, lic, page])
    for k, (name, url, _, _) in enumerate(PHOTOS, 1):
        path = out / name
        if path.exists():
            continue
        for attempt in range(4):
            try:
                data = urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60).read()
                break
            except urllib.error.HTTPError as e:
                print(f"  {name}: {e.code}、{30 * (attempt + 1)}秒待ってやり直します", flush=True)
                time.sleep(30 * (attempt + 1))
        else:
            print(f"  {name}: 取れませんでした（あとで再実行してください）")
            continue
        path.write_bytes(data)
        print(f"{k}/{len(PHOTOS)} {name}", flush=True)
        time.sleep(2)
    print(f"保存先: {out}（{len(list(out.glob('*.jpg')))}枚）")


if __name__ == "__main__":
    main()
