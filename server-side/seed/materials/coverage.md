# 55材料の対応・価格状況

この一覧は価格・予算廃止前の対応記録です。2026-12-15の[新方針](../../../docs/price-budget-removal.md)で、価格欄・価格未登録理由・後続価格調査は現行要件から外れます。今回は文書のみで、元のcatalog/prices JSONと一覧の測定値は変更しません。栄養用の食品対応・調理状態・未対応理由は引き続き参照し、第3段階で栄養のみのレポートへ更新します。

2026-12-15取得資料。食品対応45件、価格44件（採用した代理換算の範囲で全額43・部分1）、未登録11件。MLの55材料IDは維持し、購入/加工材料はサーバー内部IDで管理します。

100g入力の材料費は参考推定です。加工経路の仮定・統計分類の代理価格を含み、実費ではありません。原料の購入基準価格は[prices.json](prices.json)、根拠・後続作業は[README](README.md)を参照してください。

| ML ID | 栄養食品 | 価格区分・購入材料 | さかのぼる加工経路 | 100g入力の推定費用 / 状態 |
| --- | --- | --- | --- | --- |
| `egg_whites` | 12015 / ゆで | egg / `egg_whole_raw` | 卵白・ゆで → 全卵・ゆで → 鶏卵・殻つき購入 | 80円 / estimated |
| `chicken` | 11288 / 焼き | poultry / `chicken_breast_raw` | 鶏むね・皮なし焼き → 鶏むね・皮なし生 | 184円 / estimated |
| `scrambled_eggs` | 12022 / いり | 後続対応 | 卵・乳・油等の標準配合と歩留まりをC06で決定 | 未登録 |
| `broccoli` | 06264 / ゆで | vegetable / `broccoli_raw` | ブロッコリー・ゆで → ブロッコリー　花序　生 | 123円 / estimated |
| `cauliflower` | 06055 / ゆで | vegetable / `cauliflower_raw` | カリフラワー・ゆで → カリフラワー　花序　生 | 196円 / estimated |
| `fish` | 未対応 | fish / `fish_other_cut_raw` | 他の鮮魚・切り身の代理・焼き → 他の鮮魚・切り身の代理・生 | 297円 / estimated |
| `cheese_pizza` | 未対応 | 後続対応 | 生地・チーズ・ソース等の標準配合をC06で決定 | 未登録 |
| `berries` | 07124 / 生 | fruit / `blueberry_raw` | ブルーベリー　生 | 127円 / estimated |
| `carrot` | 06213 / ゆで | vegetable / `carrot_raw` | にんじん・皮つきゆで → （にんじん類）　にんじん　根　皮つき　生 | 52円 / estimated |
| `salmon` | 10136 / 焼き | fish / `salmon_cut_raw` | さけ類切り身・焼き → さけ類切り身・生 | 366円 / estimated |
| `sweet_potato` | 02046 / 蒸し | vegetable / `sweet_potato_raw` | さつまいも・皮つき蒸し → ＜いも類＞　（さつまいも類）　さつまいも　塊根　皮つき　生 | 71円 / estimated |
| `caesar_salad` | 未対応 | 後続対応 | 野菜・ドレッシング・具材の標準配合をC06で決定 | 未登録 |
| `cherry_tomatoes` | 06183 / 生 | vegetable / `cherry_tomato_raw` | （トマト類）　赤色ミニトマト　果実　生 | 109円 / estimated |
| `beef` | 11268 / 焼き | beef / `beef_imported_rib_raw` | 輸入牛リブロース・焼き → 輸入牛リブロース・脂身つき生 | 571円 / estimated |
| `pork` | 11124 / 焼き | pork / `pork_loin_raw` | 豚ロース・焼き → 豚ロース・脂身つき生 | 243円 / estimated |
| `squash` | 06049 / ゆで | vegetable / `squash_raw` | 西洋かぼちゃ・ゆで → （かぼちゃ類）　西洋かぼちゃ　果実　生 | 76円 / estimated |
| `pineapple` | 07097 / 生 | fruit / `pineapple_raw` | パインアップル　生 | 285円 / estimated |
| `apple` | 07176 / 生 | fruit / `apple_raw` | りんご　皮つき　生 | 78円 / estimated |
| `watermelon` | 07077 / 生 | fruit / `watermelon_raw` | すいか　赤肉種　生 | 191円 / estimated |
| `mixed_greens` | 未対応 | 後続対応 | 葉菜の構成比をC06の複合材料として定義 | 未登録 |
| `roasted_potatoes` | 未対応 | vegetable / `potato_peeled_raw` | ローストポテト・いも分のみ → じゃがいも・加熱 → じゃがいも・皮なし生 | 58円 / partial |
| `brussels_sprouts` | 06284 / ゆで | vegetable / `brussels_sprouts_raw` | 芽キャベツ・ゆで → めキャベツ　結球葉　生 | 97円 / estimated |
| `cantaloupe` | 07174 / 生 | fruit / `cantaloupe_raw` | メロン　露地メロン　赤肉種　生 | 200円 / estimated |
| `arugula` | 06319 / 生 | vegetable / `arugula_raw` | ルッコラ　葉　生 | 99円 / estimated |
| `grapes` | 07178 / 生 | fruit / `grapes_raw` | ぶどう　皮つき　生 | 227円 / estimated |
| `spinach_raw` | 06267 / 生 | vegetable / `spinach_raw_raw` | ほうれんそう　葉　通年平均　生 | 169円 / estimated |
| `sausage` | 11307 / 焼き | processed_meat / `sausage_purchased` | ウインナー・焼き → ＜畜肉類＞　ぶた　［ソーセージ類］　ウインナーソーセージ　ウインナーソーセージ | 223円 / estimated |
| `chicken_thighs` | 11222 / 焼き | poultry / `chicken_thigh_raw` | 鶏もも・皮つき焼き → ＜鳥肉類＞　にわとり　［若どり・主品目］　もも　皮つき　生 | 266円 / estimated |
| `corn_on_the_cob` | 06176 / ゆで | vegetable / `corn_raw` | とうもろこし・ゆで可食種子 → （とうもろこし類）　スイートコーン　未熟種子　生 | 146円 / estimated |
| `olives` | 07038 / 加工品等（食品名参照） | 後続対応 | オリーブ塩漬けの購入価格・排液/種除去後重量の根拠を追加する | 未登録 |
| `steak` | 11268 / 焼き | beef / `beef_imported_rib_raw` | 輸入牛リブロース・焼き → 輸入牛リブロース・脂身つき生 | 571円 / estimated |
| `pizza` | 未対応 | 後続対応 | 生地・トッピング等の標準配合をC06で決定 | 未登録 |
| `wheat_berry` | 未対応 | whole_grain / `wheat_grain_raw` | wheat_berry・調理後 → 小麦粒・乾燥 | 未登録 |
| `white_rice` | 01088 / 炊飯 | rice / `rice_white_raw` | 精白米ごはん → こめ　［水稲穀粒］　精白米　うるち米 | 34円 / estimated |
| `almonds` | 05040 / いり | nuts / `almond_purchased` | いりアーモンド・無塩購入 | 383円 / estimated |
| `cucumbers` | 06065 / 生 | vegetable / `cucumbers_raw` | きゅうり　果実　生 | 90円 / estimated |
| `green_beans` | 06011 / ゆで | vegetable / `green_beans_raw` | さやいんげん・ゆで → いんげんまめ　さやいんげん　若ざや　生 | 350円 / estimated |
| `yam` | 未対応 | 後続対応 | ヤムの種・調理状態を特定して対応する購入材料と歩留まりを決める。日本のながいも等へ自動置換しない | 未登録 |
| `tofu` | 04032 / 加工品等（食品名参照） | vegetable / `tofu_raw` | だいず　［豆腐・油揚げ類］　木綿豆腐 | 29円 / estimated |
| `eggplant` | 06192 / ゆで | vegetable / `eggplant_raw` | なす・ゆで → （なす類）　なす　果実　生 | 96円 / estimated |
| `quinoa` | 未対応 | whole_grain / `quinoa_raw` | quinoa・調理後 → キヌア・乾燥 | 未登録 |
| `bacon` | 11315 / 焼き | processed_meat / `bacon_purchased` | ばらベーコン・焼き → ＜畜肉類＞　ぶた　［ベーコン類］　ばらベーコン　ばらベーコン | 440円 / estimated |
| `bell_peppers` | 06247 / 生 | vegetable / `bell_pepper_red_raw` | （ピーマン類）　赤ピーマン　果実　生 | 107円 / estimated |
| `mushroom` | 08032 / ゆで | vegetable / `mushroom_raw` | マッシュルーム・ゆで → マッシュルーム　生 | 181円 / estimated |
| `lettuce` | 06312 / 生 | vegetable / `lettuce_raw` | （レタス類）　レタス　土耕栽培　結球葉　生 | 102円 / estimated |
| `brown_rice` | 01085 / 炊飯 | rice / `rice_brown_raw` | 玄米ごはん → 玄米・乾燥 | 25円 / estimated |
| `zucchini` | 06116 / 生 | vegetable / `zucchini_raw` | ズッキーニ　果実　生 | 84円 / estimated |
| `kale` | 06080 / 生 | vegetable / `kale_raw` | ケール　葉　生 | 100円 / estimated |
| `chard` | 06261 / 生 | vegetable / `chard_raw` | ふだんそう　葉　生 | 97円 / estimated |
| `tomatoes` | 06182 / 生 | vegetable / `tomatoes_raw` | （トマト類）　赤色トマト　果実　生 | 111円 / estimated |
| `mustard_greens` | 06052 / 生 | vegetable / `mustard_greens_raw` | からしな　葉　生 | 97円 / estimated |
| `millet` | 未対応 | whole_grain / `millet_grain_raw` | millet・調理後 → きび・乾燥（ミレット代理） | 未登録 |
| `radishes` | 06240 / 生 | vegetable / `radish_raw` | はつかだいこん　根　生 | 128円 / estimated |
| `cabbage` | 06061 / 生 | vegetable / `cabbage_raw` | （キャベツ類）　キャベツ　結球葉　生 | 40円 / estimated |
| `vinaigrette` | 17040 / 加工品等（食品名参照） | 後続対応 | 油・酢等の標準配合または密度付き購入品の根拠をC06で決定 | 未登録 |
