from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class CsvInputPaths:
    company_csv: Path
    sector_csv: Path
    macro_csv: Path
    event_csv: Path


@dataclass
class PostgresTableConfig:
    company_table: str = "company_prices"
    sector_table: str = "sector_prices"
    macro_table: str = "macro_indicators"
    event_table: str = "market_events"
    ingestion_runs_table: str = "data_ingestion_runs"
    market_refresh_runs_table: str = "market_refresh_runs"
    training_runs_table: str = "ml_training_runs"
    company_market_snapshots_table: str = "company_market_snapshots"
    sector_market_snapshots_table: str = "sector_market_snapshots"
    macro_market_snapshots_table: str = "macro_market_snapshots"
    company_market_snapshot_current_table: str = "company_market_snapshot_current"
    sector_market_snapshot_current_table: str = "sector_market_snapshot_current"
    macro_market_snapshot_current_table: str = "macro_market_snapshot_current"
    company_predictions_table: str = "company_predictions_current"
    sector_predictions_table: str = "sector_predictions_current"
    latest_snapshot_table: str = "latest_company_snapshot"
    company_clusters_table: str = "company_clusters_current"
    feature_importance_table: str = "feature_importance_current"
    model_registry_table: str = "ml_model_registry_current"


@dataclass
class PostgresConfig:
    host: str
    port: int
    database: str
    user: str
    schema: str = "public"
    password: str | None = None
    password_env: str | None = "PGPASSWORD"
    sslmode: str = "require"
    connect_timeout: int = 10
    tables: PostgresTableConfig = field(default_factory=PostgresTableConfig)


@dataclass
class DataSourceConfig:
    type: str = "postgres"
    csv: CsvInputPaths | None = None
    postgres: PostgresConfig | None = None


@dataclass
class FeatureConfig:
    return_windows: list[int] = field(default_factory=lambda: [1, 3, 7])
    volatility_windows: list[int] = field(default_factory=lambda: [7, 30])
    moving_average_windows: list[int] = field(default_factory=lambda: [7, 30])
    correlation_window: int = 30
    beta_window: int = 30
    target_horizon: int = 3
    min_history: int = 35


@dataclass
class SplitConfig:
    train_fraction: float = 0.7
    validation_fraction: float = 0.15

    @property
    def test_fraction(self) -> float:
        return 1.0 - self.train_fraction - self.validation_fraction


@dataclass
class ModelConfig:
    alpha: float = 1.0


@dataclass
class ClusterConfig:
    n_clusters: int = 4
    max_iter: int = 50


@dataclass
class ScheduleConfig:
    enabled: bool = False
    timezone: str = "America/New_York"
    daily_hour: int = 18
    daily_minute: int = 0
    run_ingestion_before_training: bool = True


@dataclass
class TrackedCompanyConfig:
    ticker: str
    company: str


@dataclass
class TrackedSectorConfig:
    name: str
    etf: str
    companies: list[TrackedCompanyConfig] = field(default_factory=list)


@dataclass
class UniverseConfig:
    sectors: list[TrackedSectorConfig] = field(default_factory=list)


@dataclass
class MarketApiConfig:
    provider: str = "alpha_vantage"
    api_key_env: str = "ALPHA_VANTAGE_API_KEY"
    base_url: str = "https://www.alphavantage.co/query"
    function: str = "TIME_SERIES_DAILY"
    quote_function: str = "GLOBAL_QUOTE"
    quote_entitlement: str | None = None
    outputsize: str = "compact"
    rate_limit_seconds: float = 15.0
    request_timeout_seconds: int = 30


@dataclass
class MacroApiConfig:
    provider: str = "fred"
    api_key_env: str = "FRED_API_KEY"
    base_url: str = "https://api.stlouisfed.org/fred/series/observations"
    request_timeout_seconds: int = 30
    lookback_days: int = 400
    series: dict[str, str] = field(
        default_factory=lambda: {
            "oil": "DCOILBRENTEU",
            "cpi": "CPIAUCSL",
            "fed_rate": "FEDFUNDS",
            "sp500": "SP500",
        }
    )


@dataclass
class IngestionConfig:
    enabled: bool = True
    market_api: MarketApiConfig = field(default_factory=MarketApiConfig)
    macro_api: MacroApiConfig = field(default_factory=MacroApiConfig)
    universe: UniverseConfig = field(default_factory=UniverseConfig)
    event_seed_csv: Path | None = None


@dataclass
class MarketRefreshConfig:
    enabled: bool = True
    interval_hours: int = 1
    minute_offset: int = 5


@dataclass
class TrainingConfig:
    data_source: DataSourceConfig
    features: FeatureConfig = field(default_factory=FeatureConfig)
    split: SplitConfig = field(default_factory=SplitConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    cluster: ClusterConfig = field(default_factory=ClusterConfig)
    schedule: ScheduleConfig = field(default_factory=ScheduleConfig)
    ingestion: IngestionConfig = field(default_factory=IngestionConfig)
    market_refresh: MarketRefreshConfig = field(default_factory=MarketRefreshConfig)
    artifacts_dir: Path = Path("artifacts/model_v1")
    seed: int = 42

    @property
    def inputs(self) -> CsvInputPaths:
        if self.data_source.csv is None:
            raise ValueError("CSV inputs are not configured for this training config.")
        return self.data_source.csv

    @property
    def postgres(self) -> PostgresConfig | None:
        return self.data_source.postgres


def _resolve_path(base_dir: Path, raw_path: str) -> Path:
    path = Path(raw_path)
    if path.is_absolute():
        return path
    return (base_dir / path).resolve()


def load_training_config(path: str | Path) -> TrainingConfig:
    config_path = Path(path).resolve()
    base_dir = config_path.parent.parent if config_path.parent.name == "configs" else config_path.parent

    with config_path.open("r", encoding="utf-8") as handle:
        raw_config = yaml.safe_load(handle) or {}

    data_source_raw = raw_config.get("data_source")
    if data_source_raw is None:
        inputs_raw = raw_config.get("inputs", {})
        data_source = DataSourceConfig(
            type="csv",
            csv=CsvInputPaths(
                company_csv=_resolve_path(base_dir, inputs_raw["company_csv"]),
                sector_csv=_resolve_path(base_dir, inputs_raw["sector_csv"]),
                macro_csv=_resolve_path(base_dir, inputs_raw["macro_csv"]),
                event_csv=_resolve_path(base_dir, inputs_raw["event_csv"]),
            ),
        )
    else:
        source_type = data_source_raw.get("type", "csv")
        if source_type == "csv":
            csv_raw = data_source_raw.get("csv", {})
            data_source = DataSourceConfig(
                type="csv",
                csv=CsvInputPaths(
                    company_csv=_resolve_path(base_dir, csv_raw["company_csv"]),
                    sector_csv=_resolve_path(base_dir, csv_raw["sector_csv"]),
                    macro_csv=_resolve_path(base_dir, csv_raw["macro_csv"]),
                    event_csv=_resolve_path(base_dir, csv_raw["event_csv"]),
                ),
            )
        elif source_type == "postgres":
            postgres_raw = data_source_raw.get("postgres", {})
            data_source = DataSourceConfig(
                type="postgres",
                postgres=PostgresConfig(
                    host=postgres_raw["host"],
                    port=int(postgres_raw.get("port", 5432)),
                    database=postgres_raw["database"],
                    user=postgres_raw["user"],
                    schema=postgres_raw.get("schema", "public"),
                    password=postgres_raw.get("password"),
                    password_env=postgres_raw.get("password_env", "PGPASSWORD"),
                    sslmode=postgres_raw.get("sslmode", "require"),
                    connect_timeout=int(postgres_raw.get("connect_timeout", 10)),
                    tables=PostgresTableConfig(**postgres_raw.get("tables", {})),
                ),
            )
        else:
            raise ValueError(f"Unsupported data source type: {source_type}")

    features = FeatureConfig(**raw_config.get("features", {}))
    split = SplitConfig(**raw_config.get("split", {}))
    model = ModelConfig(**raw_config.get("model", {}))
    cluster = ClusterConfig(**raw_config.get("cluster", {}))
    schedule = ScheduleConfig(**raw_config.get("schedule", {}))

    ingestion_raw = raw_config.get("ingestion", {})
    market_api = MarketApiConfig(**ingestion_raw.get("market_api", {}))
    macro_api = MacroApiConfig(**ingestion_raw.get("macro_api", {}))
    universe_sectors: list[TrackedSectorConfig] = []
    for sector_raw in ingestion_raw.get("universe", {}).get("sectors", []):
        companies = [TrackedCompanyConfig(**company_raw) for company_raw in sector_raw.get("companies", [])]
        universe_sectors.append(
            TrackedSectorConfig(
                name=sector_raw["name"],
                etf=sector_raw["etf"],
                companies=companies,
            )
        )
    event_seed_csv_raw = ingestion_raw.get("event_seed_csv")
    event_seed_csv = _resolve_path(base_dir, event_seed_csv_raw) if event_seed_csv_raw else None
    ingestion = IngestionConfig(
        enabled=bool(ingestion_raw.get("enabled", True)),
        market_api=market_api,
        macro_api=macro_api,
        universe=UniverseConfig(sectors=universe_sectors),
        event_seed_csv=event_seed_csv,
    )
    market_refresh = MarketRefreshConfig(**raw_config.get("market_refresh", {}))

    artifacts_dir_raw = raw_config.get("artifacts_dir", "artifacts/model_v1")
    artifacts_dir = _resolve_path(base_dir, artifacts_dir_raw)

    if split.test_fraction <= 0:
        raise ValueError("Train and validation fractions must leave room for a test split.")

    return TrainingConfig(
        data_source=data_source,
        features=features,
        split=split,
        model=model,
        cluster=cluster,
        schedule=schedule,
        ingestion=ingestion,
        market_refresh=market_refresh,
        artifacts_dir=artifacts_dir,
        seed=int(raw_config.get("seed", 42)),
    )
