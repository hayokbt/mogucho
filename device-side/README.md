# Android（A）

既存のGradle・Composeプロジェクトを継承しています。現在はホーム・撮影・写真確認・解析中・結果・失敗の6画面のUIデモがあります。画面内の「デモ」から切り替えられます。固定データとイラストを使い、実際の撮影・API通信・DB保存は行いません。[デザイン進捗](../docs/android-design.md)を参照してください。

作業ルートは`app/src/main/java/com/example/device_side/`です。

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
