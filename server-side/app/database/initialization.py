"""スキーマと任意CSV seedを1トランザクションで生成する。既存DBは上書きしない。"""
import csv
import math
import os
from pathlib import Path
import sqlite3

from app.database.connection import (
    APPLICATION_ID, SCHEMA_VERSION, TABLES, connect_database, transaction, validate_database,
)
from app.database.repositories import MasterRepository

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def apply_schema(connection: sqlite3.Connection) -> None:
    # executescriptは既存トランザクションをcommitするため使わない。
    statement = ""
    for line in SCHEMA_PATH.read_text(encoding="utf-8").splitlines(keepends=True):
        statement += line
        if sqlite3.complete_statement(statement):
            connection.execute(statement)
            statement = ""
    if statement.strip():
        raise ValueError("スキーマSQLが完結していません")
    connection.execute(f"PRAGMA application_id = {APPLICATION_ID}")
    connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def load_seed(connection: sqlite3.Connection, seed_dir: Path) -> None:
    """table名.csvを親→子の順に取込む。空欄はNULL、未指定列はDDLの既定値。"""
    if not seed_dir.is_dir():
        raise ValueError(f"seedディレクトリが見つかりません: {seed_dir}")
    unexpected = {path.stem for path in seed_dir.glob("*.csv")} - set(TABLES)
    if unexpected:
        raise ValueError(f"未対応のseedファイルです: {', '.join(sorted(unexpected))}")
    for table in TABLES:
        path = seed_dir / f"{table}.csv"
        if not path.exists():
            continue
        types = {row["name"]: row["type"] for row in connection.execute(f'PRAGMA table_info("{table}")')}
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            headers = reader.fieldnames
            if not headers or len(headers) != len(set(headers)) or not set(headers) <= types.keys():
                raise ValueError(f"{path.name}: 不正な列名または重複した列があります")
            columns = ", ".join(f'"{name}"' for name in headers)
            marks = ", ".join("?" for _ in headers)
            for line, row in enumerate(reader, start=2):
                try:
                    if None in row or any(value is None for value in row.values()):
                        raise ValueError("列数がヘッダーと一致しません")
                    values = [_value(row[name], types[name]) for name in headers]
                    connection.execute(f'INSERT INTO "{table}" ({columns}) VALUES ({marks})', values)
                except (ValueError, OverflowError, sqlite3.Error) as exc:
                    raise ValueError(f"{path.name}:{line}: {exc}") from exc


def _value(raw: str, column_type: str):
    value = raw.strip()
    if value == "":
        return None
    if column_type == "INTEGER":
        return int(value)
    if column_type == "REAL":
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("数値は有限値を指定してください")
        return result
    return value


def initialize_database(path: str | Path, *, seed_dir: str | Path | None = None) -> dict[str, int]:
    """新規パス専用。失敗時はロールバックして今回作成した空DBも除去する。"""
    target = Path(path).expanduser().absolute()
    target.parent.mkdir(parents=True, exist_ok=True)
    # 排他作成で、同時実行や既存DB/シンボリックリンクの上書きも防ぐ。
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(fd)
    try:
        connection = connect_database(target, read_only=False)
        try:
            with transaction(connection):
                apply_schema(connection)
                if seed_dir is not None:
                    load_seed(connection, Path(seed_dir))
                validate_database(connection)
                if connection.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise ValueError("DB整合性検査に失敗しました")
                counts = MasterRepository(connection).counts()
        finally:
            connection.close()
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return counts
