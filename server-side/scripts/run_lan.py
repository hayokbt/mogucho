"""IPの手入力なしでAndroidから見つけられる開発用サーバーを起動する。"""
import argparse
import logging
from dataclasses import replace
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings
from app.main import create_app
from app.services.lan import default_service_name


def main() -> None:
    parser = argparse.ArgumentParser(description="同一LANへもぐちょAPIを広告して起動")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--name", default=default_service_name(), help="Androidで選ぶ名前。PCごとに一意にする")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535 or not 1 <= len(args.name.encode("utf-8")) <= 63:
        parser.error("ポートは1〜65535、名前はUTF-8で1〜63バイトにしてください")
    try:
        import zeroconf  # noqa: F401
    except ImportError:
        parser.error("uv sync --locked --extra inference --extra lan を実行してください")
    import uvicorn
    logging.basicConfig(level=logging.INFO)
    settings = replace(Settings.from_env(), lan_port=args.port, lan_service_name=args.name)
    uvicorn.run(create_app(settings), host="0.0.0.0", port=args.port, workers=1)


if __name__ == "__main__":
    main()
