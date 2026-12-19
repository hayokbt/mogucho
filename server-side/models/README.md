# 推論用モデル一式（B → A / C）

画像解析には以下の材料モデルに加え、料理判定モデルも必要です。`server-side/`で`uv run --locked --extra inference python scripts/download_food_detector.py`を実行すると、`models/food_detector/csatv2-v2/`へ固定版を取得・検証します。LAN環境では`--extra lan`も付けます。新しいモデルもGit対象外です。[出典・導入・拒否動作](../../docs/non-food-rejection.md)を参照してください。

受領した同一版の3ファイルをまとめて配置し、`MOGUCHO_MODEL_DIR`で指定します。

```text
ingredient_model/v1.1.0/
├── model_weights.pth
├── model_config.json
└── ingredient_labels.json
```

このフォルダの中身はREADMEを除きGit対象外です。cloneだけではモデル一式は取得できません。モデル定義・推論コードは`ml/`で共有します。

2026-12-19に、ユーザー指定の[共有Driveのv1.1.0フォルダ](https://drive.google.com/drive/folders/1-xBe5K0IDajypaHFK-_XvZ69lMM76PFe?usp=sharing)から上記3ファイルをこのPCへ取得しました。重みは259,569,411バイト、3モデルの平均・55材料です。CPU復元・実写真の推論・解析APIのHTTP 200を確認しました。別PCでも同じフォルダから取得してください。[LAN実機試験手順と検証結果](../../docs/lan-device-testing.md)を参照してください。

CはCPU復元、ラベル数・材料ID・マスター版の整合性を確認し、Aも結合時に自分のPCへ同じ一式を配置します。詳細は[モデル契約](../../docs/contracts/ml.md)へ。

サーバーの任意CPUロードは実装済みです。`inference` extraと`PYTHONPATH`を設定する[起動手順](../README.md#任意のcpuモデル接続)を参照してください。モデルは起動時に1回だけ読み込みます。
