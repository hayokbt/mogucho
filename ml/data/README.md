# 学習・評価データ（B）

Nutrition5kのRGB画像・CSV・公式分割、GT_Mensa_2025の外部評価データを別々に配置します。このフォルダの中身はREADMEを除きGit対象外です。

Nutrition5kは必要なRGB・メタデータだけを取得し、公式train/testを維持します。検証はtrain側から皿単位で分離します。GT_Mensa_2025は学習・閾値調整・モデル選択に使いません。

取得の詳細は[環境構築PDF](../../docs/references/food_app_environment_setup_v1.1.pdf)のp.4を参照し、版・画像数・取得日・ライセンスを[出典台帳](../../docs/data-sources.md)へ記録してください。現段階でデータは取得していません。
