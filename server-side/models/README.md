# 推論用モデル一式（B → A / C）

今後、同一版の3ファイルをまとめて置きます。

```text
ingredient_model/v1.0.0/
├── model_weights.pth
├── model_config.json
└── ingredient_labels.json
```

これは配置例であり、モデルの実在や採用版を示しません。重み・設定・ラベルは現段階ではありません。このフォルダの中身はREADMEを除きGit対象外です。モデル定義・推論コードは`ml/`で共有します。

CはCPU復元、ラベル数・材料ID・マスター版の整合性を確認し、Aも結合時に自分のPCへ同じ一式を配置します。詳細は[モデル契約](../../docs/contracts/ml.md)へ。
