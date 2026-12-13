# Android（A）

既存のGradle・Composeプロジェクトを継承しています。現在はホーム・撮影・写真確認・解析中・結果・失敗に加え、食事履歴・食事詳細・食費/予算・メニュー推薦・料理詳細・育成・プロフィール・今日の栄養・予算設定・予算未設定・推薦候補なしの計17画面のUIデモがあります。ホームの「デモ」から全画面を選択でき、下部ナビから履歴・食費・推薦・育成へ移動できます。ホーム右上のAアイコンからプロフィール、エネルギーカードから今日の栄養を開けます。履歴の記録や推薦の料理をタップすると詳細を表示します。プロフィール・予算設定は入力デザインの確認のみで、記録編集・外部レシピは案内表示です。固定データとイラストを使い、実際の撮影・API通信・DB保存は行いません。[デザイン進捗](../docs/android-design.md)を参照してください。

育成キャラクター10枚は`app/src/main/res/drawable-nodpi/egg_level_*.png`に配置しています。番号とレベルの対応は`a_android/growth/EggCharacters.kt`で管理し、育成画面のプレビュー操作でLv.1〜10を切り替えられます。ホームの相棒はLv.3（ゆで卵）の表示例です。素材の原本はDownloadsに保持しています。

作業ルートは`app/src/main/java/com/example/device_side/`です。

画面は`a_android/ui/screens/`に1画面1ファイルでまとめ、各画面のPreviewも同じファイルに置いています。画面を編集するときは、`HomeScreen.kt`、`GrowthScreen.kt`など対象画面のファイルを開いてください。

- `a_android/ui/MealDesignApp.kt`：画面切り替えとデモの状態管理
- `a_android/ui/MealComponents.kt`：ヘッダー・ボタン・下部ナビなどの共通部品
- `a_android/ui/MealDemoData.kt`：サンプルの食事・料理データ
- `a_android/ui/EggCharacter.kt`：キャラクター画像の表示と全レベルのPreview
- `a_android/ui/MealDesignTheme.kt`・`MealIllustration.kt`：共通テーマ・食事イラスト

| 担当 | 場所 | 内容 |
| --- | --- | --- |
| A | `a_android/ui/`、`navigation/`、`state/` | 画面・遷移・ViewModel |
| A | `a_android/camera/`、`network/`、`links/` | 撮影・通信・外部ブラウザ |
| A | `a_android/growth/`、既存`ui/theme/`、`res/` | 育成ロジック・演出・素材・テーマ |
| A | `a_android/data/local/` | Room DB・Entity・DAO |
| A | `a_android/data/settings/`、`a_android/data/repository/` | DataStore・履歴保存・編集・削除 |
| A | `a_android/domain/`、`app/src/main/assets/` | 栄養基準・予算/栄養集計・経験値イベント保存 |

役割分担v1.2に合わせ、旧`c_internal/`の未実装ファイルは`a_android/data/`・`domain/`へ移し、package宣言と担当コメントを更新しました。画面の動作・機能は変更していません。Cとの連携はREST APIで行います。

UIデモ以外の各Kotlinファイルには実装予定を記載しています。CameraX・Navigation・Retrofit・Room・DataStore等は、Aが実装を始めるときに互換性を確認して追加してください。

`INTERNET`・`ACCESS_LOCAL_NETWORK`を宣言し、HTTP許可はdebug用Manifestに置いています。Android 17以降のLAN実行時許可とカメラ権限処理はAが通信・撮影機能の実装時に追加します。

[全体README](../README.md) / [起動手順](../docs/setup.md) / [担当一覧](../docs/roles.md)
