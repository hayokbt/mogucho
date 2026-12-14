"""SQLite接続・トランザクション・スキーマの準備確認。"""
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
import sqlite3
from typing import Iterator

SCHEMA_VERSION = 1
APPLICATION_ID = 0x4D4F4755  # MOGU
TABLES = (
    "foods", "food_nutrition", "ingredients", "ingredient_food_mappings",
    "ingredient_prices", "recipes", "recipe_ingredients", "recipe_nutrition", "dataset_metadata",
)


def connect_database(path: str | Path, *, read_only: bool = True) -> sqlite3.Connection:
    """既存DBだけを開く。読み書き時もDBを暗黙生成しない。呼出側でcloseする。"""
    mode = "ro" if read_only else "rw"
    uri = Path(path).expanduser().resolve().as_uri() + "?mode=" + mode
    connection = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
    except BaseException:
        connection.close()
        raise
    return connection


@contextmanager
def database_connection(path: str | Path, *, read_only: bool = True) -> Iterator[sqlite3.Connection]:
    connection = connect_database(path, read_only=read_only)
    try:
        yield connection
    finally:
        connection.close()


@contextmanager
def transaction(connection: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    if connection.in_transaction:
        raise ValueError("トランザクションの入れ子には対応していません")
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise


def validate_database(connection: sqlite3.Connection) -> None:
    if connection.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
        raise ValueError("もぐちょのマスターDBではありません")
    if connection.execute("PRAGMA user_version").fetchone()[0] != SCHEMA_VERSION:
        raise ValueError("サポートしていないDBスキーマ版です")
    names = {row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
    if names != set(TABLES):
        raise ValueError("共通マスターの9テーブルが揃っていません")
    # 各テーブルを実際に読み、破損や参照不能を準備済みとしない。
    for table in TABLES:
        columns = [(row["name"], row["type"], row["notnull"], row["pk"])
                   for row in connection.execute(f'PRAGMA table_info("{table}")')]
        if columns != _expected_columns()[table]:
            raise ValueError(f"{table}の列定義がスキーマと一致しません")
        connection.execute(f'SELECT * FROM "{table}" LIMIT 0')
    if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("外部キーに不整合があります")


@lru_cache(maxsize=1)
def _expected_columns() -> dict[str, list[tuple]]:
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    try:
        connection.executescript(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        return {table: [(row["name"], row["type"], row["notnull"], row["pk"])
                        for row in connection.execute(f'PRAGMA table_info("{table}")')]
                for table in TABLES}
    finally:
        connection.close()


def database_is_ready(path: str | Path) -> bool:
    try:
        with database_connection(path) as connection:
            validate_database(connection)
        return True
    except (sqlite3.Error, ValueError, OSError):
        return False
