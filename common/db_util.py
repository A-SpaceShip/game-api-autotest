"""SQLite 查询工具：接口断言之外，再直接查库确认数据真的落库。"""
import sqlite3
from pathlib import Path
from typing import Any, Iterable

from common.logger import logger


class DbUtil:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=5)
        conn.row_factory = sqlite3.Row
        return conn

    def query_one(self, sql: str, params: Iterable[Any] = ()) -> dict | None:
        logger.debug(f"SQL 查询: {sql} | 参数: {tuple(params)}")
        conn = self._connect()
        try:
            row = conn.execute(sql, tuple(params)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def query_all(self, sql: str, params: Iterable[Any] = ()) -> list[dict]:
        logger.debug(f"SQL 查询: {sql} | 参数: {tuple(params)}")
        conn = self._connect()
        try:
            return [dict(row) for row in conn.execute(sql, tuple(params)).fetchall()]
        finally:
            conn.close()

    def query_value(self, sql: str, params: Iterable[Any] = (), default=None):
        row = self.query_one(sql, params)
        if row is None:
            return default
        return list(row.values())[0]
