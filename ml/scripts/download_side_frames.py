"""Nutrition5k の「横から撮った動画」から写真を切り出して、学習用の写真を増やす。

使い方（ml フォルダで。最初に1回だけ: uv add imageio-ffmpeg）:
  小さく試す（5皿だけ）:
    uv run scripts/download_side_frames.py --limit 5
  本番（train と unused の皿すべて。時間がかかるので寝る前に。止めても、もう一度実行すれば続きから）:
    uv run scripts/download_side_frames.py

やること（1皿ずつ）:
  1. その皿の動画（カメラA〜Dのうち --cameras 本。1本 約7MB、1皿 約30MB）をダウンロードする
  2. 動画の中から --frames 枚のコマを切り出す（皿がゆっくり回るので、コマごとに少し違う向きになる）
  3. 横長(16:9)の真ん中を 4:3 に切り、640x480 の jpg で保存する（真上の写真と同じ大きさ）
  4. 動画は消す（ディスクには切り出した写真だけが残る。全部で1〜2GBくらい。ダウンロードは全部で70GBくらい）
出力（Git対象外）: data/nutrition5k/side_frames/<dish_id>/camera_B_00.jpg など
                   data/nutrition5k/side_frames/index.csv（dish_id, 写真の場所）

対象は ②で train / unused にした皿だけ。val・test・excluded の皿は使わない
（val は真上の写真だけで採点し続けるため。test は最後の1回まで見ないため）。
データの出典: Nutrition5k（Google Research, CC BY 4.0）。docs/data-sources.md に追記すること。
"""
import argparse
import csv
import json
import random
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import imageio_ffmpeg

API = "https://storage.googleapis.com/storage/v1/b/nutrition5k_dataset/o"
FILES = "https://storage.googleapis.com/nutrition5k_dataset/"
PREFIX = "nutrition5k_dataset/imagery/side_angles/"
MAX_VIDEO_MB = 100  # まれに数GBの動画があるので、大きすぎるものは使わない


def list_cameras(dish_id: str) -> dict[str, int]:
    """その皿にある動画の {カメラ名: バイト数}"""
    q = urllib.parse.urlencode({"prefix": f"{PREFIX}{dish_id}/", "fields": "items(name,size)"})
    with urllib.request.urlopen(f"{API}?{q}", timeout=60) as r:
        items = json.load(r).get("items", [])
    return {i["name"].rsplit("/", 1)[-1].removesuffix(".h264"): int(i["size"]) for i in items
            if i["name"].endswith(".h264")}


def extract_frames(video: Path, out_dir: Path, camera: str, frames: int) -> list[Path]:
    """動画から等間隔に frames 枚を切り出す。動画は28コマくらいなので、0, 9, 18 コマ目など。"""
    step = max(28 // frames, 1)
    select = "+".join(f"eq(n\\,{k * step})" for k in range(frames))
    pattern = out_dir / f"{camera}_%02d.jpg"
    subprocess.run([
        imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-i", str(video),
        "-vf", f"select='{select}',crop=ih*4/3:ih,scale=640:480",
        "-fps_mode", "vfr", "-q:v", "3", "-start_number", "0", str(pattern),
    ], check=True)
    return sorted(out_dir.glob(f"{camera}_*.jpg"))


def process_dish(dish_id: str, out_root: Path, n_cameras: int, frames: int, seed: int) -> list[Path]:
    out_dir = out_root / dish_id
    done = sorted(out_dir.glob("*.jpg")) if out_dir.exists() else []
    if (out_dir / "_done").exists():
        return done  # 前回終わっている
    cams = {c: s for c, s in list_cameras(dish_id).items() if s <= MAX_VIDEO_MB * 1e6}
    # どのカメラを使うかは皿ごとにランダム（ただし毎回同じ結果になるように dish_id で固定）
    chosen = random.Random(f"{seed}-{dish_id}").sample(sorted(cams), min(n_cameras, len(cams)))
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for cam in chosen:
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / f"{cam}.h264"
            for attempt in range(3):
                try:
                    urllib.request.urlretrieve(f"{FILES}{PREFIX}{dish_id}/{cam}.h264", video)
                    break
                except OSError:
                    if attempt == 2:
                        raise
                    time.sleep(5)
            paths += extract_frames(video, out_dir, cam, frames)
    (out_dir / "_done").write_text("ok", encoding="utf-8")
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processed", default="data/processed/nutrition5k_v1")
    ap.add_argument("--out", default="data/nutrition5k/side_frames")
    ap.add_argument("--cameras", type=int, default=4, help="1皿あたり何本の動画を使うか（最大4。カメラごとに見る角度が違う）")
    ap.add_argument("--frames", type=int, default=2, help="動画1本から何枚切り出すか（同じ動画のコマはよく似ているので少なめ）")
    ap.add_argument("--limit", type=int, default=0, help="0より大きいと、この皿数だけ（試し用）")
    ap.add_argument("--workers", type=int, default=4, help="同時にダウンロードする数")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    with open(Path(args.processed) / "dishes.csv", encoding="utf-8", newline="") as f:
        dish_ids = [r["dish_id"] for r in csv.DictReader(f) if r["split"] in ("train", "unused")]
    if args.limit > 0:
        dish_ids = dish_ids[:args.limit]
    out_root = Path(args.out)
    out_root.mkdir(parents=True, exist_ok=True)
    print(f"対象 {len(dish_ids)}皿（train・unused）、1皿あたり 動画{args.cameras}本 × {args.frames}枚")

    results, failed, t0 = {}, [], time.perf_counter()
    with ThreadPoolExecutor(args.workers) as pool:
        futures = {pool.submit(process_dish, d, out_root, args.cameras, args.frames, args.seed): d
                   for d in dish_ids}
        for k, fut in enumerate(as_completed(futures), 1):
            d = futures[fut]
            try:
                results[d] = fut.result()
            except Exception as e:  # 1皿の失敗で全体を止めない
                failed.append(d)
                print(f"  失敗 {d}: {e}")
            if k % 50 == 0 or k == len(dish_ids):
                n_img = sum(len(v) for v in results.values())
                print(f"  {k}/{len(dish_ids)}皿  写真 {n_img}枚  {time.perf_counter() - t0:.0f}秒")

    # index.csv は、今ある写真すべてで作り直す（途中で止めて再開しても正しくなる）
    rows = [(d, p.relative_to(out_root).as_posix()) for d in dish_ids
            for p in sorted((out_root / d).glob("*.jpg")) if (out_root / d / "_done").exists()]
    with open(out_root / "index.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["dish_id", "path"])
        w.writerows(rows)
    print(f"完了: 写真 {len(rows)}枚（{len({r[0] for r in rows})}皿）→ {out_root / 'index.csv'}")
    if failed:
        print(f"失敗 {len(failed)}皿（もう一度実行すると、やり直します）: {failed[:10]}")


if __name__ == "__main__":
    main()
