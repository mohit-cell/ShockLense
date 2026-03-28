from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path

import pandas as pd
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from impact_dashboard.config import PostgresConfig


def _resolve_password(config: PostgresConfig) -> str | None:
    if config.password:
        return config.password
    if config.password_env:
        return os.getenv(config.password_env)
    return os.getenv("PGPASSWORD")


def connect_postgres(config: PostgresConfig) -> psycopg.Connection:
    return psycopg.connect(
        host=config.host,
        port=config.port,
        dbname=config.database,
        user=config.user,
        password=_resolve_password(config),
        sslmode=config.sslmode,
        connect_timeout=config.connect_timeout,
    )


def fetch_postgres_table(config: PostgresConfig, table_name: str, columns: list[str]) -> pd.DataFrame:
    identifier = sql.Identifier(config.schema, table_name)
    column_list = sql.SQL(", ").join(sql.Identifier(column) for column in columns)
    query = sql.SQL("SELECT {columns} FROM {table} ORDER BY date").format(
        columns=column_list,
        table=identifier,
    )
    with connect_postgres(config) as conn, conn.cursor() as cur:
        cur.execute(query)
        rows = cur.fetchall()
        names = [desc.name for desc in cur.description]
    return pd.DataFrame(rows, columns=names)


def apply_schema_file(config: PostgresConfig, schema_path: str | Path) -> None:
    schema_sql = Path(schema_path).read_text(encoding="utf-8")
    with connect_postgres(config) as conn:
        conn.execute(schema_sql)
        conn.commit()


def _normalize_records(frame: pd.DataFrame) -> list[tuple]:
    records: list[tuple] = []
    for row in frame.itertuples(index=False, name=None):
        normalized = []
        for value in row:
            if isinstance(value, (dict, list)):
                normalized.append(Jsonb(value))
            elif pd.isna(value):
                normalized.append(None)
            elif isinstance(value, pd.Timestamp):
                normalized.append(value.to_pydatetime())
            else:
                normalized.append(value)
        records.append(tuple(normalized))
    return records


def _insert_query(config: PostgresConfig, table_name: str, columns: list[str]) -> sql.Composed:
    insert_columns = sql.SQL(", ").join(sql.Identifier(column) for column in columns)
    placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in columns)
    return sql.SQL("INSERT INTO {table} ({columns}) VALUES ({values})").format(
        table=sql.Identifier(config.schema, table_name),
        columns=insert_columns,
        values=placeholders,
    )


def upsert_dataframe(
    config: PostgresConfig,
    table_name: str,
    frame: pd.DataFrame,
    conflict_columns: list[str],
) -> None:
    if frame.empty:
        return

    columns = frame.columns.tolist()
    insert_columns = sql.SQL(", ").join(sql.Identifier(column) for column in columns)
    placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in columns)
    conflict_targets = sql.SQL(", ").join(sql.Identifier(column) for column in conflict_columns)
    update_columns = [column for column in columns if column not in conflict_columns]
    update_clause = sql.SQL(", ").join(
        sql.SQL("{column} = EXCLUDED.{column}").format(column=sql.Identifier(column))
        for column in update_columns
    )
    query = sql.SQL(
        "INSERT INTO {table} ({columns}) VALUES ({values}) "
        "ON CONFLICT ({conflicts}) DO UPDATE SET {updates}"
    ).format(
        table=sql.Identifier(config.schema, table_name),
        columns=insert_columns,
        values=placeholders,
        conflicts=conflict_targets,
        updates=update_clause,
    )

    records = _normalize_records(frame)
    with connect_postgres(config) as conn, conn.cursor() as cur:
        cur.executemany(query, records)
        conn.commit()


def replace_tables(config: PostgresConfig, table_frames: dict[str, pd.DataFrame]) -> None:
    with connect_postgres(config) as conn, conn.cursor() as cur:
        for table_name, frame in table_frames.items():
            cur.execute(sql.SQL("DELETE FROM {table}").format(table=sql.Identifier(config.schema, table_name)))
            if frame.empty:
                continue
            insert_query = _insert_query(config, table_name, frame.columns.tolist())
            cur.executemany(insert_query, _normalize_records(frame))
        conn.commit()


def ensure_training_runs_table(config: PostgresConfig) -> None:
    table = sql.Identifier(config.schema, config.tables.training_runs_table)
    query = sql.SQL(
        """
        CREATE TABLE IF NOT EXISTS {table} (
            id BIGSERIAL PRIMARY KEY,
            trigger_source TEXT NOT NULL,
            started_at TIMESTAMPTZ NOT NULL,
            finished_at TIMESTAMPTZ NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT,
            target_column TEXT,
            train_rows INTEGER,
            validation_rows INTEGER,
            test_rows INTEGER,
            metrics_json JSONB,
            artifacts_dir TEXT
        )
        """
    ).format(table=table)
    with connect_postgres(config) as conn:
        conn.execute(query)
        conn.commit()


def ensure_ingestion_runs_table(config: PostgresConfig) -> None:
    table = sql.Identifier(config.schema, config.tables.ingestion_runs_table)
    query = sql.SQL(
        """
        CREATE TABLE IF NOT EXISTS {table} (
            id BIGSERIAL PRIMARY KEY,
            trigger_source TEXT NOT NULL,
            started_at TIMESTAMPTZ NOT NULL,
            finished_at TIMESTAMPTZ NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT,
            company_rows INTEGER,
            sector_rows INTEGER,
            macro_rows INTEGER,
            event_rows INTEGER,
            metadata_json JSONB
        )
        """
    ).format(table=table)
    with connect_postgres(config) as conn:
        conn.execute(query)
        conn.commit()


def ensure_market_refresh_runs_table(config: PostgresConfig) -> None:
    table = sql.Identifier(config.schema, config.tables.market_refresh_runs_table)
    query = sql.SQL(
        """
        CREATE TABLE IF NOT EXISTS {table} (
            id BIGSERIAL PRIMARY KEY,
            trigger_source TEXT NOT NULL,
            started_at TIMESTAMPTZ NOT NULL,
            finished_at TIMESTAMPTZ NOT NULL,
            status TEXT NOT NULL,
            error_message TEXT,
            company_rows INTEGER,
            sector_rows INTEGER,
            macro_rows INTEGER,
            metadata_json JSONB
        )
        """
    ).format(table=table)
    with connect_postgres(config) as conn:
        conn.execute(query)
        conn.commit()


def log_ingestion_run(
    config: PostgresConfig,
    trigger_source: str,
    started_at: datetime,
    finished_at: datetime,
    status: str,
    row_counts: dict[str, int] | None,
    metadata: dict[str, object] | None,
    error_message: str | None = None,
) -> None:
    ensure_ingestion_runs_table(config)
    query = sql.SQL(
        """
        INSERT INTO {table} (
            trigger_source,
            started_at,
            finished_at,
            status,
            error_message,
            company_rows,
            sector_rows,
            macro_rows,
            event_rows,
            metadata_json
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
        """
    ).format(table=sql.Identifier(config.schema, config.tables.ingestion_runs_table))
    with connect_postgres(config) as conn, conn.cursor() as cur:
        cur.execute(
            query,
            (
                trigger_source,
                started_at.astimezone(timezone.utc),
                finished_at.astimezone(timezone.utc),
                status,
                error_message,
                row_counts.get("company") if row_counts else None,
                row_counts.get("sector") if row_counts else None,
                row_counts.get("macro") if row_counts else None,
                row_counts.get("event") if row_counts else None,
                json.dumps(metadata or {}),
            ),
        )
        conn.commit()


def log_market_refresh_run(
    config: PostgresConfig,
    trigger_source: str,
    started_at: datetime,
    finished_at: datetime,
    status: str,
    row_counts: dict[str, int] | None,
    metadata: dict[str, object] | None,
    error_message: str | None = None,
) -> None:
    ensure_market_refresh_runs_table(config)
    query = sql.SQL(
        """
        INSERT INTO {table} (
            trigger_source,
            started_at,
            finished_at,
            status,
            error_message,
            company_rows,
            sector_rows,
            macro_rows,
            metadata_json
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
        """
    ).format(table=sql.Identifier(config.schema, config.tables.market_refresh_runs_table))
    with connect_postgres(config) as conn, conn.cursor() as cur:
        cur.execute(
            query,
            (
                trigger_source,
                started_at.astimezone(timezone.utc),
                finished_at.astimezone(timezone.utc),
                status,
                error_message,
                row_counts.get("company") if row_counts else None,
                row_counts.get("sector") if row_counts else None,
                row_counts.get("macro") if row_counts else None,
                json.dumps(metadata or {}),
            ),
        )
        conn.commit()


def log_training_run(
    config: PostgresConfig,
    trigger_source: str,
    started_at: datetime,
    finished_at: datetime,
    status: str,
    artifacts_dir: str | None,
    metrics: dict[str, dict[str, float]] | None,
    rows: dict[str, int] | None,
    target_column: str | None,
    error_message: str | None = None,
) -> None:
    ensure_training_runs_table(config)
    query = sql.SQL(
        """
        INSERT INTO {table} (
            trigger_source,
            started_at,
            finished_at,
            status,
            error_message,
            target_column,
            train_rows,
            validation_rows,
            test_rows,
            metrics_json,
            artifacts_dir
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
        """
    ).format(table=sql.Identifier(config.schema, config.tables.training_runs_table))
    with connect_postgres(config) as conn, conn.cursor() as cur:
        cur.execute(
            query,
            (
                trigger_source,
                started_at.astimezone(timezone.utc),
                finished_at.astimezone(timezone.utc),
                status,
                error_message,
                target_column,
                rows.get("train") if rows else None,
                rows.get("validation") if rows else None,
                rows.get("test") if rows else None,
                json.dumps(metrics or {}),
                artifacts_dir,
            ),
        )
        conn.commit()
