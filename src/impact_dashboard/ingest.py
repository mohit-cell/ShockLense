from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
import os
import ssl
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import certifi
import pandas as pd

from impact_dashboard.config import IngestionConfig, TrainingConfig, load_training_config
from impact_dashboard.db import upsert_dataframe


@dataclass
class IngestionArtifacts:
    row_counts: dict[str, int]
    metadata: dict[str, object]


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Environment variable {name} is required for ingestion.")
    return value


def _read_json(url: str, timeout_seconds: int) -> dict[str, object]:
    if os.getenv("IMPACT_SKIP_SSL_VERIFY") == "1":
        ssl_context = ssl._create_unverified_context()
    else:
        ca_bundle = os.getenv("IMPACT_CA_BUNDLE") or certifi.where()
        ssl_context = ssl.create_default_context(cafile=ca_bundle)
    request = Request(url, headers={"User-Agent": "impact-dashboard-ingestion/0.1"})
    with urlopen(request, timeout=timeout_seconds, context=ssl_context) as response:
        return json.loads(response.read().decode("utf-8"))


class AlphaVantageClient:
    def __init__(self, config: IngestionConfig) -> None:
        self.config = config.market_api
        self.api_key = _require_env(self.config.api_key_env)
        self._last_request_monotonic: float | None = None

    def _throttle(self) -> None:
        if self._last_request_monotonic is None:
            return
        elapsed = time.monotonic() - self._last_request_monotonic
        remaining = self.config.rate_limit_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def fetch_daily_close(self, symbol: str) -> pd.DataFrame:
        self._throttle()
        query = urlencode(
            {
                "function": self.config.function,
                "symbol": symbol,
                "outputsize": self.config.outputsize,
                "apikey": self.api_key,
            }
        )
        payload = _read_json(f"{self.config.base_url}?{query}", self.config.request_timeout_seconds)
        self._last_request_monotonic = time.monotonic()

        if "Error Message" in payload:
            raise RuntimeError(f"Alpha Vantage error for {symbol}: {payload['Error Message']}")
        if "Note" in payload:
            raise RuntimeError(f"Alpha Vantage rate limit hit for {symbol}: {payload['Note']}")

        time_series = payload.get("Time Series (Daily)")
        if not isinstance(time_series, dict):
            raise RuntimeError(f"Unexpected Alpha Vantage payload for {symbol}.")

        rows = []
        for timestamp, values in time_series.items():
            if not isinstance(values, dict):
                continue
            rows.append(
                {
                    "date": pd.to_datetime(timestamp),
                    "close": float(values["4. close"]),
                }
            )
        if not rows:
            raise RuntimeError(f"No daily price rows returned for {symbol}.")
        return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


class FredClient:
    def __init__(self, config: IngestionConfig) -> None:
        self.config = config.macro_api
        self.api_key = _require_env(self.config.api_key_env)

    def fetch_series(self, series_id: str, observation_start: date) -> pd.DataFrame:
        query = urlencode(
            {
                "series_id": series_id,
                "api_key": self.api_key,
                "file_type": "json",
                "observation_start": observation_start.isoformat(),
                "sort_order": "asc",
            }
        )
        payload = _read_json(f"{self.config.base_url}?{query}", self.config.request_timeout_seconds)
        observations = payload.get("observations")
        if not isinstance(observations, list):
            raise RuntimeError(f"Unexpected FRED payload for {series_id}.")

        rows = []
        for observation in observations:
            if not isinstance(observation, dict):
                continue
            raw_value = observation.get("value")
            if raw_value in (None, "."):
                continue
            rows.append(
                {
                    "date": pd.to_datetime(observation["date"]),
                    "value": float(raw_value),
                }
            )

        if not rows:
            raise RuntimeError(f"No observation rows returned for FRED series {series_id}.")
        return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


def _build_company_and_sector_frames(config: TrainingConfig) -> tuple[pd.DataFrame, pd.DataFrame]:
    client = AlphaVantageClient(config.ingestion)
    company_frames: list[pd.DataFrame] = []
    sector_frames: list[pd.DataFrame] = []

    for sector in config.ingestion.universe.sectors:
        sector_prices = client.fetch_daily_close(sector.etf).assign(
            sector=sector.name,
            sector_etf=sector.etf,
        )
        sector_frames.append(sector_prices[["date", "sector", "sector_etf", "close"]])

        for company in sector.companies:
            company_prices = client.fetch_daily_close(company.ticker).assign(
                ticker=company.ticker,
                company=company.company,
                sector=sector.name,
            )
            company_frames.append(company_prices[["date", "ticker", "company", "sector", "close"]])

    if not company_frames or not sector_frames:
        raise ValueError("No tracked sectors or companies are configured for ingestion.")

    company_frame = pd.concat(company_frames, ignore_index=True).sort_values(["ticker", "date"]).reset_index(drop=True)
    sector_frame = pd.concat(sector_frames, ignore_index=True).sort_values(["sector", "date"]).reset_index(drop=True)
    return company_frame, sector_frame


def _build_macro_frame(config: TrainingConfig, calendar_start: pd.Timestamp, calendar_end: pd.Timestamp) -> pd.DataFrame:
    client = FredClient(config.ingestion)
    series_frames: list[pd.Series] = []
    observation_start = max(
        date.today() - timedelta(days=config.ingestion.macro_api.lookback_days),
        calendar_start.date(),
    )

    for field_name, series_id in config.ingestion.macro_api.series.items():
        frame = client.fetch_series(series_id, observation_start=observation_start)
        series = frame.set_index("date")["value"].rename(field_name)
        series_frames.append(series)

    macro = pd.concat(series_frames, axis=1).sort_index()
    business_calendar = pd.date_range(start=calendar_start, end=calendar_end, freq="B")
    macro = macro.reindex(business_calendar).sort_index().ffill()
    macro = macro.dropna(subset=list(config.ingestion.macro_api.series.keys()))
    macro.index.name = "date"
    return macro.reset_index()


def _load_event_seed(config: TrainingConfig) -> pd.DataFrame:
    if config.ingestion.event_seed_csv is None or not config.ingestion.event_seed_csv.exists():
        return pd.DataFrame(columns=["date", "event_name", "event_type", "region", "severity"])
    event = pd.read_csv(config.ingestion.event_seed_csv)
    expected = {"date", "event_name", "event_type", "severity"}
    missing = expected.difference(event.columns)
    if missing:
        missing_list = ", ".join(sorted(missing))
        raise ValueError(f"Event seed CSV is missing required columns: {missing_list}")
    if "region" not in event.columns:
        event["region"] = "global"
    event["date"] = pd.to_datetime(event["date"])
    return event[["date", "event_name", "event_type", "region", "severity"]].sort_values("date").reset_index(drop=True)


def run_ingestion(config: TrainingConfig) -> IngestionArtifacts:
    if config.postgres is None:
        raise ValueError("Ingestion requires a PostgreSQL-backed config.")
    if not config.ingestion.enabled:
        raise ValueError("Ingestion is disabled in the provided config.")

    company_frame, sector_frame = _build_company_and_sector_frames(config)
    calendar_start = min(company_frame["date"].min(), sector_frame["date"].min())
    calendar_end = max(company_frame["date"].max(), sector_frame["date"].max())
    macro_frame = _build_macro_frame(config, calendar_start=calendar_start, calendar_end=calendar_end)
    event_frame = _load_event_seed(config)

    upsert_dataframe(config.postgres, config.postgres.tables.company_table, company_frame, ["date", "ticker"])
    upsert_dataframe(config.postgres, config.postgres.tables.sector_table, sector_frame, ["date", "sector"])
    upsert_dataframe(config.postgres, config.postgres.tables.macro_table, macro_frame, ["date"])
    if not event_frame.empty:
        upsert_dataframe(config.postgres, config.postgres.tables.event_table, event_frame, ["date", "event_name"])

    metadata = {
        "market_provider": config.ingestion.market_api.provider,
        "macro_provider": config.ingestion.macro_api.provider,
        "sector_count": len(config.ingestion.universe.sectors),
        "company_count": sum(len(sector.companies) for sector in config.ingestion.universe.sectors),
        "market_symbols": [sector.etf for sector in config.ingestion.universe.sectors]
        + [company.ticker for sector in config.ingestion.universe.sectors for company in sector.companies],
        "macro_series": config.ingestion.macro_api.series,
    }
    return IngestionArtifacts(
        row_counts={
            "company": int(len(company_frame)),
            "sector": int(len(sector_frame)),
            "macro": int(len(macro_frame)),
            "event": int(len(event_frame)),
        },
        metadata=metadata,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest fresh market and macro data into PostgreSQL.")
    parser.add_argument("--config", default="configs/training.yaml", help="Path to the YAML config file.")
    parser.add_argument("--trigger-source", default="manual", help="Label for what initiated the ingestion run.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_training_config(args.config)
    from impact_dashboard.jobs import run_ingestion_job

    artifacts = run_ingestion_job(config, trigger_source=args.trigger_source)
    summary = {
        "trigger_source": args.trigger_source,
        "row_counts": artifacts.row_counts,
        "metadata": artifacts.metadata,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
