"""ダミーpredictの動作確認。実行（mlフォルダで）: uv run scripts/try_predict.py"""
import json

from PIL import Image

from food_ml import predict

image = Image.new("RGB", (224, 224), color=(200, 150, 100))  # 仮の画像（茶色一色）
result = predict(image)
print(json.dumps(result, ensure_ascii=False, indent=2))

total = sum(i["estimated_weight_g"] for i in result["ingredients"]) + result["unidentified_weight_g"]
assert abs(total - result["estimated_total_weight_g"]) < 1e-6, "総重量が合っていません"
print("OK: 形も総重量のルールも設計どおりです")
