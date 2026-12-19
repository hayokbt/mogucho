"""サーバー設定。相対の環境変数パスはserver-side/から解決する。"""
from dataclasses import dataclass
import os
from pathlib import Path

SERVER_ROOT = Path(__file__).resolve().parent.parent
MAX_IMAGE_BYTES = 10_000_000  # 10MB（十進）、multipartヘッダーは含めない。
MAX_IMAGE_PIXELS = 25_000_000  # 圧縮率の高い巨大画像の展開を制限する。


def _path(value: str) -> Path:
    path = Path(value).expanduser()
    return (path if path.is_absolute() else SERVER_ROOT / path).resolve()


@dataclass(frozen=True)
class Settings:
    database_path: Path = SERVER_ROOT / "data" / "food_master.db"
    model_directory: Path | None = None
    lan_port: int | None = None
    lan_service_name: str | None = None

    @classmethod
    def from_env(cls) -> "Settings":
        model = os.environ.get("MOGUCHO_MODEL_DIR")
        return cls(
            database_path=_path(os.environ.get("MOGUCHO_DB_PATH", "data/food_master.db")),
            model_directory=_path(model) if model else None,
        )
