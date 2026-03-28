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

from impact_dashboard.config import TrainingConfig, load_training_config
from impact_dashboard.db import replace_tables, upsert_dataframe


MACRO_LABELS = {
    "oil": "Oil",
    "cpi": "CPI",
    "fed_rate": "Fed Rate",
    "sp500": "S&P 500",
}


@dataclass
class MarketRefreshArtifacts:
    row_counts: dict[str, int]
    metadata: dict[str, object]


def _require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ValueError(f"Environment variable {name} is required for market refresh.")
    return value


def _read_json(url: str, timeout_seconds: int) -> dict[str, object]:
    if os.getenv("IMPACT_SKIP_SSL_VERIFY") == "1":
        ssl_context = ssl._create_unverified_context()
    else:
        ca_bundle = os.getenv("IMPACT_CA_BUNDLE") or certifi.where()
        ssl_context = ssl.create_default_context(cafile=ca_bundle)
    request = Request(url, headers={"User-Agent": "impact-dashboard-market-refresh/0.1"})
    with urlopen(request, timeout=timeout_seconds, context=ssl_context) as response:
        return json.loads(response.read().decode("utf-8"))


class AlphaVantageQuoteClient:
    def __init__(self, config: TrainingConfig) -> None:
        self.market_api = config.ingestion.market_api
        self.api_key = _require_env(self.market_api.api_key_env)
        self._last_request_monotonic: float | None = None

    def _throttle(self) -> None:
        if self._last_request_monotonic is None:
            return
        elapsed = time.monotonic() - self._last_request_monotonic
        remaining = self.market_api.rate_limit_seconds - elapsed
        if remaining > 0:
            time.sleep(remaining)

    def fetch_quote(self, symbol: str) -> dict[str, object]:
        self._throttle()
        query_params = {
            "function": self.market_api.quote_function,
            "symbol": symbol,
            "apikey": self.api_key,
        }
        if self.market_api.quote_entitlement:
            query_params["entitlement"] = self.market_api.quote_entitlement
        payload = _read_json(
            f"{self.market_api.base_url}?{urlencode(query_params)}",
            self.market_api.request_timeout_seconds,
        )
        self._last_request_monotonic = time.monotonic()

        if "Error Message" in payload:
            raise RuntimeError(f"Alpha Vantage error for {symbol}: {payload['Error Message']}")
        if "Note" in payload:
            raise RuntimeError(f"Alpha Vantage rate limit hit for {symbol}: {payload['Note']}")

        quote = payload.get("Global Quote")
        if not isinstance(quote, dict) or not quote:
            raise RuntimeError(f"Unexpected Alpha Vantage quote payload for {symbol}.")
        return quote


class FredLatestClient:
    def __init__(self, config: TrainingConfig) -> None:
        self.macro_api = config.ingestion.macro_api
        self.api_key = _require_env(self.macro_api.api_key_env)

    def fetch_latest_value(self, series_id: str) -> tuple[pd.Timestamp, float]:
        observation_start = date.today() - timedelta(days=max(30, self.macro_api.lookback_days))
        query = urlencode(
            {
                "series_id": series_id,
                "api_key": self.api_key,
                "file_type": "json",
                "observation_start": observation_start.isoformat(),
                "sort_order": "asc",
            }
        )
        payload = _read_json(f"{self.macro_api.base_url}?{query}", self.macro_api.request_timeout_seconds)
        observations = payload.get("observations")
        if not isinstance(observations, list):
            raise RuntimeError(f"Unexpected FRED payload for {series_id}.")

        latest_date: pd.Timestamp | None = None
        latest_value: float | None = None
        for observation in observations:
            if not isinstance(observation, dict):
                continue
            raw_value = observation.get("value")
            if raw_value in (None, "."):
                continue
            latest_date = pd.to_datetime(observation["date"])
            latest_value = float(raw_value)

        if latest_date is None or latest_value is None:
            raise RuntimeError(f"No usable observations returned for FRED series {series_id}.")
        return latest_date, latest_value


def _parse_quote_value(raw: str | None) -> float | None:
    if raw is None or raw == "":
        return None
    return float(str(raw).replace("%", "").strip())


def _parse_quote_int(raw: str | None) -> int | None:
    if raw is None or raw == "":
        return None
    return int(float(raw))


def _build_quote_frames(config: TrainingConfig, snapshot_time: datetime) -> tuple[pd.DataFrame, pd.DataFrame]:
    client = AlphaVantageQuoteClient(config)
    company_rows: list[dict[str, object]] = []
    sector_rows: list[dict[str, object]] = []

    for sector in config.ingestion.universe.sectors:
        sector_quote = client.fetch_quote(sector.etf)
        sector_rows.append(
            {
                "snapshot_time": snapshot_time,
                "market_date": pd.to_datetime(sector_quote.get("07. latest trading day")),
                "sector": sector.name,
                "sector_etf": sector.etf,
                "price": float(sector_quote["05. price"]),
                "previous_close": _parse_quote_value(sector_quote.get("08. previous close")),
                "change_amount": _parse_quote_value(sector_quote.get("09. change")),
                "change_percent": _parse_quote_value(sector_quote.get("10. change percent")),
                "volume": _parse_quote_int(sector_quote.get("06. volume")),
                "source": "alpha_vantage_global_quote",
            }
        )
        for company in sector.companies:
            quote = client.fetch_quote(company.ticker)
            company_rows.append(
                {
                    "snapshot_time": snapshot_time,
                    "market_date": pd.to_datetime(quote.get("07. latest trading day")),
                    "ticker": company.ticker,
                    "company": company.company,
                    "sector": sector.name,
                    "price": float(quote["05. price"]),
                    "previous_close": _parse_quote_value(quote.get("08. previous close")),
                    "change_amount": _parse_quote_value(quote.get("09. change")),
                    "change_percent": _parse_quote_value(quote.get("10. change percent")),
                    "volume": _parse_quote_int(quote.get("06. volume")),
                    "source": "alpha_vantage_global_quote",
                }
            )

    if not company_rows or not sector_rows:
        raise ValueError("No quote rows were produced for the tracked universe.")

    company_frame = pd.DataFrame(company_rows).sort_values(["sector", "ticker"]).reset_index(drop=True)
    sector_frame = pd.DataFrame(sector_rows).sort_values("sector").reset_index(drop=True)
    return company_frame, sector_frame


def _build_macro_snapshot_frame(config: TrainingConfig, snapshot_time: datetime) -> pd.DataFrame:
    client = FredLatestClient(config)
    rows = []
    for field_name, series_id in config.ingestion.macro_api.series.items():
        observation_date, value = client.fetch_latest_value(series_id)
        rows.append(
            {
                "snapshot_time": snapshot_time,
                "observation_date": observation_date,
                "series_name": field_name,
                "label": MACRO_LABELS.get(field_name, field_name),
                "value": value,
                "source": "fred_observations",
            }
        )
    return pd.DataFrame(rows).sort_values("series_name").reset_index(drop=True)


def run_market_refresh(config: TrainingConfig) -> MarketRefreshArtifacts:
    if config.postgres is None:
        raise ValueError("Market refresh requires a PostgreSQL-backed config.")
    if not config.market_refresh.enabled:
        raise ValueError("Market refresh is disabled in the provided config.")

    snapshot_time = datetime.now(timezone.utc)
    company_frame, sector_frame = _build_quote_frames(config, snapshot_time=snapshot_time)
    macro_frame = _build_macro_snapshot_frame(config, snapshot_time=snapshot_time)

    tables = config.postgres.tables
    upsert_dataframe(config.postgres, tables.company_market_snapshots_table, company_frame, ["snapshot_time", "ticker"])
    upsert_dataframe(config.postgres, tables.sector_market_snapshots_table, sector_frame, ["snapshot_time", "sector"])
    upsert_dataframe(config.postgres, tables.macro_market_snapshots_table, macro_frame, ["snapshot_time", "series_name"])
    replace_tables(
        config.postgres,
        {
            tables.company_market_snapshot_current_table: company_frame,
            tables.sector_market_snapshot_current_table: sector_frame,
            tables.macro_market_snapshot_current_table: macro_frame,
        },
    )

    metadata = {
        "market_provider": config.ingestion.market_api.provider,
        "market_quote_function": config.ingestion.market_api.quote_function,
        "quote_entitlement": config.ingestion.market_api.quote_entitlement,
        "macro_provider": config.ingestion.macro_api.provider,
        "interval_hours": config.market_refresh.interval_hours,
        "tracked_sector_count": len(config.ingestion.universe.sectors),
        "tracked_company_count": sum(len(sector.companies) for sector in config.ingestion.universe.sectors),
    }
    return MarketRefreshArtifacts(
        row_counts={
            "company": int(len(company_frame)),
            "sector": int(len(sector_frame)),
            "macro": int(len(macro_frame)),
        },
        metadata=metadata,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Refresh hourly market snapshots into PostgreSQL.")
    parser.add_argument("--config", default="configs/training.yaml", help="Path to the YAML config file.")
    parser.add_argument("--trigger-source", default="manual", help="Label for what initiated the market refresh.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_training_config(args.config)
    from impact_dashboard.jobs import run_market_refresh_job

    artifacts = run_market_refresh_job(config, trigger_source=args.trigger_source)
    summary = {
        "trigger_source": args.trigger_source,
        "row_counts": artifacts.row_counts,
        "metadata": artifacts.metadata,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
