"""固定版・約43MBの料理判定モデルを明示取得する。API起動時には取得しない。"""
import argparse
from pathlib import Path
import hashlib
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import DEFAULT_FOOD_MODEL_DIR
from app.services.food_detection import BUNDLE_FILES, MODEL_REPOSITORY, MODEL_REVISION, verify_bundle_file


def download(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name, (expected_size, _) in BUNDLE_FILES.items():
        target = directory / name
        if target.exists():
            verify_bundle_file(target)
            print(f"検証済み: {name}")
            continue
        temporary = None
        try:
            url = f"https://huggingface.co/{MODEL_REPOSITORY}/resolve/{MODEL_REVISION}/{name}"
            digest = hashlib.sha256()
            with urlopen(url, timeout=120) as response, NamedTemporaryFile(
                    dir=directory, prefix=f".{name}.", suffix=".download", delete=False) as output:
                temporary = Path(output.name)
                received = 0
                while block := response.read(1024 * 1024):
                    received += len(block)
                    if received > expected_size:
                        raise ValueError("モデルのサイズが固定版を超えました")
                    output.write(block)
                    digest.update(block)
            # 検証は最終名と同じ識別子で行い、不完全な重みは公開しない。
            if received != expected_size or digest.hexdigest() != BUNDLE_FILES[name][1]:
                raise ValueError("取得モデルの検証に失敗しました")
            temporary.replace(target)
            print(f"取得・検証済み: {name}")
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    (directory / "source.txt").write_text(
        f"Source: https://huggingface.co/{MODEL_REPOSITORY}\nRevision: {MODEL_REVISION}\nLicense: Apache-2.0\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_FOOD_MODEL_DIR)
    args = parser.parse_args()
    download(args.model_dir)


if __name__ == "__main__":
    main()
