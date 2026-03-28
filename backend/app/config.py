from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import os
from pathlib import Path

import yaml


BACKEND_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BACKEND_CONFIG = BACKEND_ROOT / "config.yaml"


@dataclass
class TableSettings:
    company_table: str = "company_prices"
    sector_table: str = "sector_prices"
    macro_table: str = "macro_indicators"
    event_table: str = "market_events"
    ingestion_runs_table: str = "data_ingestion_runs"
    market_refresh_runs_table: str = "market_refresh_runs"
    company_market_snapshots_table: str = "company_market_snapshots"
    sector_market_snapshots_table: str = "sector_market_snapshots"
    macro_market_snapshots_table: str = "macro_market_snapshots"
    company_market_snapshot_current_table: str = "company_market_snapshot_current"
    sector_market_snapshot_current_table: str = "sector_market_snapshot_current"
    macro_market_snapshot_current_table: str = "macro_market_snapshot_current"
    training_runs_table: str = "ml_training_runs"
    company_predictions_table: str = "company_predictions_current"
    sector_predictions_table: str = "sector_predictions_current"
    latest_snapshot_table: str = "latest_company_snapshot"
    company_clusters_table: str = "company_clusters_current"
    feature_importance_table: str = "feature_importance_current"
    model_registry_table: str = "ml_model_registry_current"


@dataclass
class DatabaseSettings:
    host: str
    port: int
    database: str
    user: str
    password: str | None
    schema: str
    sslmode: str
    connect_timeout: int
    tables: TableSettings = field(default_factory=TableSettings)


@dataclass
class ApiSettings:
    app_name: str = "Event Impact Explorer API"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = field(default_factory=lambda: ["*"])


@dataclass
class BackendSettings:
    api: ApiSettings
    database: DatabaseSettings
    config_path: Path


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _split_origins(value: str | None) -> list[str]:
    if not value:
        return ["*"]
    origins = [item.strip() for item in value.split(",") if item.strip()]
    return origins or ["*"]


def _resolve_password(raw_postgres: dict[str, object]) -> str | None:
    if raw_postgres.get("password"):
        return str(raw_postgres["password"])
    password_env = str(raw_postgres.get("password_env", "IMPACT_DB_PASSWORD"))
    return os.getenv(password_env) or os.getenv("PGPASSWORD")


def _load_backend_raw(config_path: Path) -> dict[str, object]:
    with config_path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


@lru_cache(maxsize=1)
def get_settings() -> BackendSettings:
    config_path = Path(os.getenv("BACKEND_CONFIG", str(DEFAULT_BACKEND_CONFIG))).resolve()
    raw = _load_backend_raw(config_path)

    postgres_raw = dict(raw.get("database", {}))
    if not postgres_raw:
        raise ValueError("Backend requires a database config inside backend/config.yaml or BACKEND_CONFIG.")

    api = ApiSettings(
        app_name=os.getenv("BACKEND_APP_NAME", str((raw.get("api") or {}).get("app_name", "Event Impact Explorer API"))),
        host=os.getenv("BACKEND_HOST", str((raw.get("api") or {}).get("host", "0.0.0.0"))),
        port=int(os.getenv("BACKEND_PORT", str((raw.get("api") or {}).get("port", 8000)))),
        cors_origins=_split_origins(os.getenv("BACKEND_CORS_ORIGINS") or ",".join((raw.get("api") or {}).get("cors_origins", ["*"]))),
    )
    database = DatabaseSettings(
        host=str(postgres_raw["host"]),
        port=int(postgres_raw.get("port", 5432)),
        database=str(postgres_raw["database"]),
        user=str(postgres_raw["user"]),
        password=_resolve_password(postgres_raw),
        schema=str(postgres_raw.get("schema", "public")),
        sslmode=str(postgres_raw.get("sslmode", "require")),
        connect_timeout=int(postgres_raw.get("connect_timeout", 10)),
        tables=TableSettings(**dict(postgres_raw.get("tables", {}))),
    )
    return BackendSettings(api=api, database=database, config_path=config_path)
