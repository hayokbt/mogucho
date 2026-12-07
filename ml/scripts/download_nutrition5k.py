"""Nutrition5k から必要な部分だけをダウンロードする（認証不要・標準ライブラリのみ）。

取得するもの:
  - metadata/   （皿ごとの材料・重量CSV、材料一覧CSV）
  - dish_ids/   （皿ID一覧と公式 train/test 分割）
  - imagery/realsense_overhead/<dish_id>/rgb.png （真上RGB画像のみ、約3490枚・約1.4GB）

使い方（ml フォルダで）:
  uv run scripts/download_nutrition5k.py
途中で止まっても、もう一度同じコマンドを実行すれば続きから再開します。
"""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BUCKET = "nutrition5k_dataset"
ROOT = "nutrition5k_dataset/"
BASE_URL = f"https://storage.googleapis.com/{BUCKET}/"
LIST_URL = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o"

SMALL_FILES = [
    "README",
    "metadata/dish_metadata_cafe1.csv",
    "metadata/dish_metadata_cafe2.csv",
    "metadata/ingredients_metadata.csv",
    "dish_ids/README",
    "dish_ids/dish_ids_all.txt",
    "dish_ids/dish_ids_cafe1.txt",
    "dish_ids/dish_ids_cafe2.txt",
    "dish_ids/splits/rgb_train_ids.txt",
    "dish_ids/splits/rgb_test_ids.txt",
    "dish_ids/splits/depth_train_ids.txt",
    "dish_ids/splits/depth_test_ids.txt",
]


def http_get(url, retries=5):
    for i in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except Exception as e:  # ネットワークの一時的な失敗は再試行
            if i == retries - 1:
                raise
            print(f"  再試行 {i + 1}/{retries}: {e}", file=sys.stderr)
            time.sleep(2 ** i)


def list_overhead_rgb():
    """真上RGB画像（rgb.png）の一覧を取得する。"""
    items, token = [], None
    while True:
        q = {
            "prefix": ROOT + "imagery/realsense_overhead/",
            "matchGlob": "**/rgb.png",
            "fields": "items(name,size),nextPageToken",
            "maxResults": "1000",
        }
        if token:
            q["pageToken"] = token
        data = json.loads(http_get(LIST_URL + "?" + urllib.parse.urlencode(q)))
        items += [(it["name"][len(ROOT):], int(it["size"])) for it in data.get("items", [])]
        token = data.get("nextPageToken")
        if not token:
            return items


def download(rel, out, size=None):
    dest = out / rel
    if dest.exists() and (size is None or dest.stat().st_size == size):
        return "skip"
    dest.parent.mkdir(parents=True, exist_ok=True)
    body = http_get(BASE_URL + ROOT + urllib.parse.quote(rel))
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(body)
    tmp.replace(dest)
    return "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/nutrition5k", help="保存先フォルダ")
    ap.add_argument("--workers", type=int, default=16, help="同時ダウンロード数")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print("1/3 メタデータと分割ファイルを取得中...")
    for rel in SMALL_FILES:
        download(rel, out)
    print(f"    完了: {len(SMALL_FILES)} ファイル")

    print("2/3 真上RGB画像の一覧を取得中...")
    items = list_overhead_rgb()
    total_mb = sum(s for _, s in items) / 1e6
    print(f"    {len(items)} 枚、合計 {total_mb:.0f} MB")

    print("3/3 画像をダウンロード中（Ctrl+C で中断しても再実行で続きから）...")
    done = skipped = failed = 0
    with ThreadPoolExecutor(args.workers) as ex:
        futs = {ex.submit(download, rel, out, size): rel for rel, size in items}
        for f in as_completed(futs):
            try:
                if f.result() == "skip":
                    skipped += 1
                else:
                    done += 1
            except Exception as e:
                failed += 1
                print(f"  失敗: {futs[f]}: {e}", file=sys.stderr)
            n = done + skipped + failed
            if n % 100 == 0 or n == len(items):
                print(f"    {n}/{len(items)}  (新規 {done} / 既存 {skipped} / 失敗 {failed})")

    print(f"完了。保存先: {out.resolve()}")
    if failed:
        print(f"{failed} 枚失敗しました。もう一度同じコマンドを実行してください。")
        sys.exit(1)


if __name__ == "__main__":
    main()
