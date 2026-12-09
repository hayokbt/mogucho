"""predictの動作確認（モデル一式から復元して、写真1枚を推論する）。

使い方（ml フォルダで）:
  uv run scripts/try_predict.py --model-dir artifacts/export/ingredient_model/v1.0.0 --image <写真のパス>
  GPUなし（C・AのPCと同じ条件）で確かめる: 末尾に --cpu を付ける
  モデルなしでダミーを確かめる: --dummy
"""
import argparse
import json
import time

from PIL import Image

import food_ml


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-dir", help="モデル一式のフォルダ")
    ap.add_argument("--image", help="写真のパス（省略すると茶色一色の仮の画像）")
    ap.add_argument("--cpu", action="store_true", help="GPUがあってもCPUで動かす")
    ap.add_argument("--dummy", action="store_true", help="ダミーのpredictを使う")
    args = ap.parse_args()

    image = Image.open(args.image) if args.image else Image.new("RGB", (640, 480), color=(200, 150, 100))
    if args.dummy:
        result = food_ml.predict_dummy(image)
    else:
        if not args.model_dir:
            raise SystemExit("--model-dir を指定してください（ダミーなら --dummy）")
        t = time.perf_counter()
        food_ml.load_model(args.model_dir, device="cpu" if args.cpu else None)
        print(f"読み込み: {time.perf_counter() - t:.1f}秒  版 {food_ml.get_model_version()}")
        food_ml.predict(image)  # 1回目は準備で遅いので、時間は2回目で測る
        t = time.perf_counter()
        result = food_ml.predict(image)
        print(f"推論: {(time.perf_counter() - t) * 1000:.0f}ミリ秒")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    total = sum(i["estimated_weight_g"] for i in result["ingredients"]) + result["unidentified_weight_g"]
    assert abs(total - result["estimated_total_weight_g"]) < 0.05, "総重量が合っていません"
    assert all(i["estimated_weight_g"] >= 0 for i in result["ingredients"]), "重さがマイナスです"
    print("OK: 形も総重量のルールも設計どおりです")


if __name__ == "__main__":
    main()
