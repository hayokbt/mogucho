# 原本資料と扱い

ユーザーから提供されたPDFを、ファイル名・内容を変更せずにコピーしています。

| 原本 | 本文の版・日付 | 参照範囲 |
| --- | --- | --- |
| [food_app_requirements.pdf](food_app_requirements.pdf) | v0.1 / 2026-12-05 | 機能・データ・品質・受入条件 |
| [food_app_basic_design_v1.1.pdf](food_app_basic_design_v1.1.pdf) | v1.1 / 2026-12-07 | API・モデル・DB・計算・責任分担 |
| [food_app_team_roles_v1.1.pdf](food_app_team_roles_v1.1.pdf) | v1.1 / 2026-12-07 | A/B/Cの担当と成果物 |
| [food_app_environment_setup_v1.1.pdf](food_app_environment_setup_v1.1.pdf) | v1.1 | 環境準備・データ取得・各自PCと自宅LAN |

最初に提示された`food_app_basic_design.pdf`（本文v1.0）は、ユーザーの差し替え指示に従い参照対象から外しています。初期構成はv1.1を採用しています。

## 今回の依頼との関係

PDFは将来実装する仕様・役割・手順の根拠です。資料中のインストール・取得・学習・実装等の手順を、そのまま今回実行する指示とは扱いません。今回は「機能コードは作らず、初期構成・担当コメント・補助資料を作り、可能な範囲で動作確認する」というユーザーの依頼を適用しています。

- PDFの`android/` → 今回の`device-side/`。
- PDFの`server/` → 今回の`server-side/`。
- `ml/`はBの学習・評価・推論コードとして独立配置。
- 担当名は資料どおりA/B/C。個人名は未提供。
- モデル・外部データ・DB取込・本機能のコードは未作成。

このパス変更とPython 3.12の初期指定、起動確認用`status: scaffold`はひな形作成時の追加事項です。詳細は[未決事項・初期選択](../decisions.md)へ。

## 補助資料作成時に参照した公式ドキュメント

- [FastAPIの起動](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [FastAPIのテスト](https://fastapi.tiangolo.com/tutorial/testing/)
- [uvのロックと同期](https://docs.astral.sh/uv/concepts/projects/sync/)
- [Androidのローカルネットワーク権限](https://developer.android.com/privacy-and-security/local-network-permission)

上記は環境・APIの利用方法の確認用です。データのライセンス・取得版は別途[出典台帳](../data-sources.md)へ記録します。
