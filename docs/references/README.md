# 原本資料と扱い

ユーザーから提供されたPDFを、ファイル名・内容を変更せずにコピーしています。

フォルダは資料一式の版ごとに分けています。要件定義は独自の版番号を持つため、フォルダ名とPDF本文の版が異なる場合があります。

```text
references/
├── README.md
├── v0.1/    最初の要件定義の原本
├── v1.1/    旧版一式（要件定義はv0.1のコピー）
└── v1.2/    現在の参照資料一式（要件定義はv0.2）
```

## v1.2：現在の参照資料

| 原本 | 本文の版・日付 | 参照範囲 |
| --- | --- | --- |
| [food_app_requirements_v0.2_fixed.pdf](v1.2/food_app_requirements_v0.2_fixed.pdf) | v0.2 / 2026-12-08 | 機能・データ・品質・受入条件 |
| [food_app_basic_design_v1.2_fixed.pdf](v1.2/food_app_basic_design_v1.2_fixed.pdf) | v1.2 / 2026-12-08 | API・モデル・DB・計算・責任分担 |
| [food_app_team_roles_v1.2_fixed.pdf](v1.2/food_app_team_roles_v1.2_fixed.pdf) | v1.2 / 2026-12-08 | A/B/Cの担当と成果物 |
| [food_app_environment_setup_v1.2_fixed.pdf](v1.2/food_app_environment_setup_v1.2_fixed.pdf) | v1.2 / 2026-12-08 | 環境準備・データ取得・各自PCと自宅LAN |

## v1.1：初期構成で使った資料

| 原本 | 本文の版 | 参照範囲 |
| --- | --- | --- |
| [food_app_requirements.pdf](v1.1/food_app_requirements.pdf) | v0.1 | 最初の要件定義のコピー |
| [food_app_basic_design_v1.1.pdf](v1.1/food_app_basic_design_v1.1.pdf) | v1.1 | API・モデル・DB・計算・責任分担 |
| [food_app_team_roles_v1.1.pdf](v1.1/food_app_team_roles_v1.1.pdf) | v1.1 | A/B/Cの担当と成果物 |
| [food_app_environment_setup_v1.1.pdf](v1.1/food_app_environment_setup_v1.1.pdf) | v1.1 | 環境準備・データ取得・各自PCと自宅LAN |

v1.1専用の要件定義はないため、[最初の要件定義v0.1](v0.1/food_app_requirements.pdf)を内容・ファイル名を変更せずにコピーしています。本文の版番号はv0.1のままです。旧版は履歴として残し、現在の設計にはv1.2一式を参照します。最初に提示された基本設計v1.0は参照対象外です。

## 今回の依頼との関係

PDFは仕様・役割・手順の根拠です。資料中のインストール・取得・学習・実装等の手順を、そのまま今回実行する指示とは扱いません。今回の依頼は、役割変更に合わせたMarkdownの更新、既存Androidデザインの進捗記録、機能を変えない範囲の`device-side/`・`server-side/`の構成・コメント整理です。`ml/`配下は変更しません。PDFは版ごとのフォルダに整理し、v1.1一式には最初の要件定義をコピーしています。

- PDFの`android/` → 今回の`device-side/`。
- PDFの`server/` → 今回の`server-side/`。
- `ml/`はBの学習・評価・推論コードとして独立配置。
- 担当名は資料どおりA/B/C。個人名は未提供。
- Android側の保存・設定・基準・集計・予算・育成保存はA、Pythonサーバー全般はC。
- 既存Androidの17画面と卵キャラクター10段階はUIデモとして記録。今回の更新では機能・見た目・操作を変更しない。
- 現在のデータ取得状況は[出典台帳](../data-sources.md)、実装状況は各領域のREADMEへ。

このパス変更とPython 3.12の初期指定、起動確認用`status: scaffold`はひな形作成時の追加事項です。詳細は[未決事項・初期選択](../decisions.md)へ。

## 補助資料作成時に参照した公式ドキュメント

- [FastAPIの起動](https://fastapi.tiangolo.com/tutorial/first-steps/)
- [FastAPIのテスト](https://fastapi.tiangolo.com/tutorial/testing/)
- [uvのロックと同期](https://docs.astral.sh/uv/concepts/projects/sync/)
- [Androidのローカルネットワーク権限](https://developer.android.com/privacy-and-security/local-network-permission)

上記は環境・APIの利用方法の確認用です。データのライセンス・取得版は別途[出典台帳](../data-sources.md)へ記録します。
