# Android（A / C）

既存のGradle・Composeプロジェクトを継承しています。現段階は起動表示だけです。

作業ルートは`app/src/main/java/com/example/device_side/`です。

| 担当 | 場所 | 内容 |
| --- | --- | --- |
| A | `a_android/ui/`、`navigation/`、`state/` | 画面・遷移・ViewModel |
| A | `a_android/camera/`、`network/`、`links/` | 撮影・通信・外部ブラウザ |
| A | `a_android/growth/`、既存`ui/theme/`、`res/` | 育成ロジック・演出・素材・テーマ |
| C | `c_internal/data/local/` | Room DB・Entity・DAO |
| C | `c_internal/data/settings/`、`repository/` | DataStore・履歴保存・編集・削除 |
| C | `c_internal/domain/`、`assets/` | 栄養基準・予算/栄養集計・経験値イベント保存 |

各Kotlinファイルのコメントに実装予定を記載しています。新しい機能の依存ライブラリはまだ追加していません。CameraX・Navigation・Retrofit・Room・DataStore等は、担当が実装を始めるときに互換性を確認して追加してください。

`INTERNET`・`ACCESS_LOCAL_NETWORK`を宣言し、HTTP許可はdebug用Manifestに置いています。Android 17以降のLAN実行時許可とカメラ権限処理はAが通信・撮影機能の実装時に追加します。

[全体README](../README.md) / [起動手順](../docs/setup.md) / [担当一覧](../docs/roles.md)
