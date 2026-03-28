from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

import pandas as pd
import psycopg
from psycopg.rows import dict_row

from app.config import BackendSettings


@contextmanager
def get_connection(settings: BackendSettings) -> Iterator[psycopg.Connection]:
    conn = psycopg.connect(
        host=settings.database.host,
        port=settings.database.port,
        dbname=settings.database.database,
        user=settings.database.user,
        password=settings.database.password,
        sslmode=settings.database.sslmode,
        connect_timeout=settings.database.connect_timeout,
        row_factory=dict_row,
    )
    try:
        yield conn
    finally:
        conn.close()


def ping_database(settings: BackendSettings) -> bool:
    with get_connection(settings) as conn, conn.cursor() as cur:
        cur.execute("SELECT 1 AS ok")
        row = cur.fetchone()
    return bool(row and row["ok"] == 1)


def fetch_all(settings: BackendSettings, query: str, params: tuple[Any, ...] | None = None) -> list[dict[str, Any]]:
    with get_connection(settings) as conn, conn.cursor() as cur:
        cur.execute(query, params or ())
        return list(cur.fetchall())


def fetch_one(settings: BackendSettings, query: str, params: tuple[Any, ...] | None = None) -> dict[str, Any] | None:
    with get_connection(settings) as conn, conn.cursor() as cur:
        cur.execute(query, params or ())
        row = cur.fetchone()
    return dict(row) if row is not None else None


def fetch_frame(settings: BackendSettings, query: str, params: tuple[Any, ...] | None = None) -> pd.DataFrame:
    rows = fetch_all(settings, query, params)
    return pd.DataFrame(rows)
