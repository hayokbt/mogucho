# 担当と作業場所

更新日: 2026-12-15。基本の担当は役割分担v1.2のA/B/Cを継続し、[価格・予算の廃止](price-budget-removal.md)を優先します。AはAndroid全般、Bは機械学習、CはPythonサーバー全般です。価格・実費・食費/予算の開発は終了し、栄養・記録・育成・栄養推薦を継続します。

| 担当 | 主な場所 | 作るもの・変更するもの | 受け渡し |
| --- | --- | --- | --- |
| A: Android/UI/育成 | `device-side/.../a_android/`、`MainActivity.kt`、テーマ/リソース | 16画面への整理、撮影/通信/外部URL、保存/育成、金額/予算の廃止 | Cと新API・表示・欠損/警告を合わせる |
| A: 端末内処理 | `a_android/data/`・`domain/`・同梱assets | 栄養目標/集計、履歴/XP、Room v1→v2移行・設定保持 | Cへ集計済み栄養/目標/上限/部分値 |
| B: 機械学習 | `ml/` | 既存55ID・重量/存在スコア・モデル復元/評価を維持。今回の変更なし | C/Aへ同一版のコード/モデル/ラベル |
| C: サーバー | `server-side/` | 価格なしAPI・SQLite v2移行、食品/材料/料理の栄養、推論統合・栄養推薦 | Aへ契約・例・起動/生成手順 |
| 共通資料 | `docs/`と各README | 方針・契約・出典・担当・検証記録 | 実装/検証に合わせて更新 |

`...`は`app/src/main/java/com/example/device_side`です。具体的な編集箇所は[Aメモ](owners/A-android.md)・[Cメモ](owners/C-internal.md)・[Android設計](android-design.md)を参照してください。

## 境界と受入

Aが個人別基準・履歴/栄養集計・育成保存を実装し、Cは算出済みの栄養値だけを推薦へ使います。サーバーにプロフィール/履歴/画像を永続保存しません。Bの出力に栄養や価格は含まれず、Cが食品対応と栄養を付与します。材料の手入力をAndroidの必須操作にしません。

| 連携 | 確認内容 | 記録 |
| --- | --- | --- |
| A ↔ C | 金額なしJSON・19栄養項目・単位・null/部分値・エラー | [API](contracts/api.md)・[データ](contracts/data.md) |
| B ↔ C | 既存6項目・55ID/index・重量/スコア・版・食品状態 | [モデル](contracts/ml.md) |
| A | 旧端末DBから履歴/栄養/XPを保全、16画面/4タブ | [Android設計](android-design.md) |
| C | 価格資料なしの取込・料理栄養、新旧DBの生成/移行 | [Cメモ](owners/C-internal.md) |

第1段階はdocs、第2段階はdevice-side、第3段階はserver-sideの専用ブランチでコミット/プッシュします。第2・第3段階のコード改修/DB移行に対応済みです。撮影・通信・実モデル・栄養推薦の結合は後続です。
