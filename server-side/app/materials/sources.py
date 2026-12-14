"""取得ファイルを固定し、更新版の混入や正誤表の二重適用を防ぐ。"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.request

from app.config import SERVER_ROOT

MANIFEST_PATH = SERVER_ROOT / "seed/materials/sources.json"


def source_manifest() -> dict:
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def checked_source(directory: Path, source_id: str) -> tuple[Path, dict]:
    source = source_manifest()[source_id]
    path = directory / source["filename"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError(f"{path.name}: SHA-256が取得記録と異なります。更新版を確認してください")
    return path, source


def download_sources(directory: Path) -> list[str]:
    directory.mkdir(parents=True, exist_ok=True)
    downloaded = []
    for source_id, source in source_manifest().items():
        path = directory / source["filename"]
        if path.exists():
            checked_source(directory, source_id)
        else:
            request = urllib.request.Request(source["url"], headers={"User-Agent": "mogucho-master/1"})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read(15_000_001)
            if len(data) > 15_000_000 or hashlib.sha256(data).hexdigest() != source["sha256"]:
                raise ValueError(f"{path.name}: 取得サイズまたはSHA-256が異なります")
            # 取得内容を検証してから作成し、既存ファイルを上書きしない。
            with path.open("xb") as output:
                output.write(data)
        downloaded.append(path.name)
    return downloaded


def record_source(connection, source_id: str, source: dict, *, remarks: str = "") -> None:
    connection.execute("""INSERT INTO dataset_metadata
        (dataset_id, dataset_name, version, source_url, license_info, imported_at, remarks)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(dataset_id) DO UPDATE SET dataset_name=excluded.dataset_name,
        version=excluded.version, source_url=excluded.source_url,
        license_info=excluded.license_info, imported_at=excluded.imported_at, remarks=excluded.remarks""",
        (source_id, source["name"], source["version"], source["url"], source["license"],
         int(datetime.now(timezone.utc).timestamp() * 1000), json.dumps({
             "sha256": source["sha256"], "checked_on": source["checked_on"],
             "processing": source["processing"], "notes": remarks,
         }, ensure_ascii=False)))
