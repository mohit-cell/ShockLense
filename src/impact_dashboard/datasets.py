from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from impact_dashboard.config import CsvInputPaths, TrainingConfig
from impact_dashboard.db import fetch_postgres_table


COMPANY_REQUIRED_COLUMNS = {"date", "ticker", "company", "sector", "close"}
SECTOR_REQUIRED_COLUMNS = {"date", "sector", "sector_etf", "close"}
MACRO_REQUIRED_COLUMNS = {"date", "oil", "cpi", "fed_rate", "sp500"}
EVENT_REQUIRED_COLUMNS = {"date", "severity"}


@dataclass
class InputTables:
    company: pd.DataFrame
    sector: pd.DataFrame
    macro: pd.DataFrame
    event: pd.DataFrame


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Expected input file at {path}")
    return pd.read_csv(path)


def _ensure_columns(frame: pd.DataFrame, required: set[str], table_name: str) -> None:
    missing = required.difference(frame.columns)
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise ValueError(f"{table_name} is missing required columns: {missing_list}")


def _standardize_dates(frame: pd.DataFrame, table_name: str) -> pd.DataFrame:
    result = frame.copy()
    result["date"] = pd.to_datetime(result["date"], errors="coerce")
    if result["date"].isna().any():
        raise ValueError(f"{table_name} has invalid values in the date column.")
    return result.sort_values("date").reset_index(drop=True)


def _load_csv_tables(paths: CsvInputPaths) -> InputTables:
    company = _read_csv(paths.company_csv)
    sector = _read_csv(paths.sector_csv)
    macro = _read_csv(paths.macro_csv)
    event = _read_csv(paths.event_csv)

    _ensure_columns(company, COMPANY_REQUIRED_COLUMNS, "company")
    _ensure_columns(sector, SECTOR_REQUIRED_COLUMNS, "sector")
    _ensure_columns(macro, MACRO_REQUIRED_COLUMNS, "macro")
    _ensure_columns(event, EVENT_REQUIRED_COLUMNS, "event")

    if "event_name" not in event.columns:
        event["event_name"] = "Unnamed Event"
    if "event_type" not in event.columns:
        event["event_type"] = "general"
    if "region" not in event.columns:
        event["region"] = "global"

    company = _standardize_dates(company, "company")
    sector = _standardize_dates(sector, "sector")
    macro = _standardize_dates(macro, "macro")
    event = _standardize_dates(event, "event")

    company["close"] = company["close"].astype(float)
    sector["close"] = sector["close"].astype(float)

    for column in ("oil", "cpi", "fed_rate", "sp500"):
        macro[column] = macro[column].astype(float)

    event["severity"] = event["severity"].astype(float)

    company = company.sort_values(["ticker", "date"]).reset_index(drop=True)
    sector = sector.sort_values(["sector", "date"]).reset_index(drop=True)
    macro = macro.sort_values("date").reset_index(drop=True)
    event = event.sort_values("date").reset_index(drop=True)

    return InputTables(company=company, sector=sector, macro=macro, event=event)


def _load_postgres_tables(config: TrainingConfig) -> InputTables:
    if config.postgres is None:
        raise ValueError("Postgres configuration is missing.")

    tables = config.postgres.tables
    company = fetch_postgres_table(
        config.postgres,
        tables.company_table,
        ["date", "ticker", "company", "sector", "close"],
    )
    sector = fetch_postgres_table(
        config.postgres,
        tables.sector_table,
        ["date", "sector", "sector_etf", "close"],
    )
    macro = fetch_postgres_table(
        config.postgres,
        tables.macro_table,
        ["date", "oil", "cpi", "fed_rate", "sp500"],
    )
    event = fetch_postgres_table(
        config.postgres,
        tables.event_table,
        ["date", "event_name", "event_type", "region", "severity"],
    )

    _ensure_columns(company, COMPANY_REQUIRED_COLUMNS, "company")
    _ensure_columns(sector, SECTOR_REQUIRED_COLUMNS, "sector")
    _ensure_columns(macro, MACRO_REQUIRED_COLUMNS, "macro")
    _ensure_columns(event, EVENT_REQUIRED_COLUMNS, "event")

    company = _standardize_dates(company, "company")
    sector = _standardize_dates(sector, "sector")
    macro = _standardize_dates(macro, "macro")
    event = _standardize_dates(event, "event")

    return InputTables(company=company, sector=sector, macro=macro, event=event)


def load_input_tables(config: TrainingConfig) -> InputTables:
    if config.data_source.type == "csv":
        return _load_csv_tables(config.inputs)
    if config.data_source.type == "postgres":
        return _load_postgres_tables(config)
    raise ValueError(f"Unsupported data source type: {config.data_source.type}")
