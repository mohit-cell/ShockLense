from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from app.config import BackendSettings
from app.db import fetch_all, fetch_frame, fetch_one, ping_database


MACRO_LABELS = {
    "oil": "Oil",
    "cpi": "CPI",
    "fed_rate": "Fed Rate",
    "sp500": "S&P 500",
}


def _safe_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return round(float(value), 4)


def _schema_table(settings: BackendSettings, table_name: str) -> str:
    return f"{settings.database.schema}.{table_name}"


def _latest_timestamp(rows: list[dict[str, Any]], key: str) -> datetime | None:
    timestamps = [row.get(key) for row in rows if row.get(key) is not None]
    return max(timestamps) if timestamps else None


def _format_training_run(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "trigger_source": row.get("trigger_source"),
        "started_at": row.get("started_at"),
        "finished_at": row.get("finished_at"),
        "status": row.get("status"),
        "rows": {
            "train": row.get("train_rows"),
            "validation": row.get("validation_rows"),
            "test": row.get("test_rows"),
        },
        "error_message": row.get("error_message"),
        "metrics": row.get("metrics_json"),
        "artifacts_dir": row.get("artifacts_dir"),
    }


def _format_ingestion_run(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "trigger_source": row.get("trigger_source"),
        "started_at": row.get("started_at"),
        "finished_at": row.get("finished_at"),
        "status": row.get("status"),
        "rows": {
            "company": row.get("company_rows"),
            "sector": row.get("sector_rows"),
            "macro": row.get("macro_rows"),
            "event": row.get("event_rows"),
        },
        "error_message": row.get("error_message"),
        "metadata": row.get("metadata_json"),
    }


def _format_market_refresh_run(row: dict[str, Any] | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {
        "trigger_source": row.get("trigger_source"),
        "started_at": row.get("started_at"),
        "finished_at": row.get("finished_at"),
        "status": row.get("status"),
        "rows": {
            "company": row.get("company_rows"),
            "sector": row.get("sector_rows"),
            "macro": row.get("macro_rows"),
        },
        "error_message": row.get("error_message"),
        "metadata": row.get("metadata_json"),
    }


def get_health_status(settings: BackendSettings) -> dict[str, Any]:
    ping_database(settings)
    return {
        "status": "ok",
        "database": "ok",
        "checked_at": datetime.now(timezone.utc),
    }


def get_sector_overview(settings: BackendSettings) -> dict[str, Any]:
    prediction_table = _schema_table(settings, settings.database.tables.sector_predictions_table)
    market_table = _schema_table(settings, settings.database.tables.sector_market_snapshot_current_table)
    query = f"""
        SELECT p.generated_at, p.date, p.sector, p.sector_etf, p.split,
               p.actual_impact_score, p.predicted_impact_score, p.company_count,
               m.snapshot_time AS market_snapshot_time, m.market_date,
               m.price AS market_price, m.previous_close AS market_previous_close,
               m.change_amount AS market_change_amount, m.change_percent AS market_change_percent,
               m.volume AS market_volume
        FROM {prediction_table} AS p
        LEFT JOIN {market_table} AS m
            ON p.sector = m.sector
        WHERE p.date = (SELECT MAX(date) FROM {prediction_table})
        ORDER BY p.predicted_impact_score DESC, p.sector ASC
    """
    rows = fetch_all(settings, query)
    if not rows:
        raise LookupError("No sector prediction rows are available yet.")

    return {
        "generated_at": rows[0]["generated_at"],
        "as_of_date": rows[0]["date"],
        "market_snapshot_time": _latest_timestamp(rows, "market_snapshot_time"),
        "sectors": rows,
    }


def get_sector_companies(settings: BackendSettings, sector: str) -> dict[str, Any]:
    latest_table = _schema_table(settings, settings.database.tables.latest_snapshot_table)
    cluster_table = _schema_table(settings, settings.database.tables.company_clusters_table)
    market_table = _schema_table(settings, settings.database.tables.company_market_snapshot_current_table)
    query = f"""
        SELECT l.generated_at, l.date, l.ticker, l.company, l.sector, l.sector_etf,
               l.target_value, l.predicted_target, l.actual_impact_score,
               l.predicted_impact_score, l.split,
               c.cluster, c.corr_with_oil, c.corr_with_sp500, c.beta_to_sector,
               c.beta_to_sp500, c.company_volatility_30d, c.excess_return_vs_sector_7d,
               c.average_target,
               m.snapshot_time AS market_snapshot_time, m.market_date,
               m.price AS market_price, m.previous_close AS market_previous_close,
               m.change_amount AS market_change_amount, m.change_percent AS market_change_percent,
               m.volume AS market_volume
        FROM {latest_table} AS l
        LEFT JOIN {cluster_table} AS c
            ON l.ticker = c.ticker
        LEFT JOIN {market_table} AS m
            ON l.ticker = m.ticker
        WHERE LOWER(l.sector) = LOWER(%s)
        ORDER BY l.predicted_impact_score DESC, l.ticker ASC
    """
    rows = fetch_all(settings, query, (sector,))
    if not rows:
        raise LookupError(f"No company snapshot rows found for sector '{sector}'.")

    return {
        "generated_at": rows[0]["generated_at"],
        "as_of_date": rows[0]["date"],
        "sector": rows[0]["sector"],
        "market_snapshot_time": _latest_timestamp(rows, "market_snapshot_time"),
        "companies": rows,
    }


def _latest_snapshot_frame(settings: BackendSettings) -> pd.DataFrame:
    table = _schema_table(settings, settings.database.tables.latest_snapshot_table)
    frame = fetch_frame(settings, f"SELECT * FROM {table} ORDER BY predicted_impact_score DESC, ticker ASC")
    if frame.empty:
        raise LookupError("No latest company snapshot data is available yet.")
    frame["date"] = pd.to_datetime(frame["date"])
    return frame


def _latest_sector_frame(settings: BackendSettings) -> pd.DataFrame:
    table = _schema_table(settings, settings.database.tables.sector_predictions_table)
    frame = fetch_frame(
        settings,
        f"""
        SELECT *
        FROM {table}
        WHERE date = (SELECT MAX(date) FROM {table})
        ORDER BY predicted_impact_score DESC, sector ASC
        """,
    )
    if frame.empty:
        raise LookupError("No latest sector prediction data is available yet.")
    frame["date"] = pd.to_datetime(frame["date"])
    return frame


def _latest_cluster_frame(settings: BackendSettings) -> pd.DataFrame:
    table = _schema_table(settings, settings.database.tables.company_clusters_table)
    return fetch_frame(settings, f"SELECT * FROM {table} ORDER BY ticker ASC")


def _parse_tickers(tickers: str | None) -> list[str]:
    if not tickers:
        return []
    return [item.strip().upper() for item in tickers.split(",") if item.strip()]


def _build_selection_context(
    settings: BackendSettings,
    sector: str | None,
    tickers: str | None,
) -> dict[str, Any]:
    latest_snapshot = _latest_snapshot_frame(settings)
    latest_sector = _latest_sector_frame(settings)
    selected_tickers = _parse_tickers(tickers)

    if selected_tickers:
        selected_companies = latest_snapshot[latest_snapshot["ticker"].isin(selected_tickers)].copy()
        if selected_companies.empty:
            raise LookupError("None of the requested tickers exist in the latest snapshot.")
        ticker_order = {ticker: index for index, ticker in enumerate(selected_tickers)}
        selected_companies["sort_order"] = selected_companies["ticker"].map(ticker_order)
        selected_companies = selected_companies.sort_values(["sort_order", "ticker"]).drop(columns=["sort_order"])
    elif sector:
        selected_companies = latest_snapshot[latest_snapshot["sector"].str.lower() == sector.lower()].copy()
        if selected_companies.empty:
            raise LookupError(f"No latest snapshot companies found for sector '{sector}'.")
        selected_companies = selected_companies.sort_values(["predicted_impact_score", "ticker"], ascending=[False, True])
    else:
        selected_companies = latest_snapshot.sort_values(["predicted_impact_score", "ticker"], ascending=[False, True]).copy()

    return {
        "as_of_date": latest_snapshot["date"].max().date(),
        "selected_companies": selected_companies.reset_index(drop=True),
        "latest_sector": latest_sector.reset_index(drop=True),
        "latest_clusters": _latest_cluster_frame(settings).reset_index(drop=True),
    }


def _build_correlation_dataset(
    settings: BackendSettings,
    sector: str | None,
    tickers: str | None,
    lookback_days: int,
) -> dict[str, Any]:
    context = _build_selection_context(settings, sector, tickers)
    selected_companies = context["selected_companies"]
    latest_sector = context["latest_sector"]

    start_date = context["as_of_date"] - timedelta(days=lookback_days)
    company_table = _schema_table(settings, settings.database.tables.company_table)
    sector_table = _schema_table(settings, settings.database.tables.sector_table)
    macro_table = _schema_table(settings, settings.database.tables.macro_table)

    company_frame = fetch_frame(
        settings,
        f"""
        SELECT date, ticker, close
        FROM {company_table}
        WHERE ticker = ANY(%s)
          AND date >= %s
        ORDER BY date ASC, ticker ASC
        """,
        (selected_companies["ticker"].tolist(), start_date),
    )
    sector_frame = fetch_frame(
        settings,
        f"""
        SELECT date, sector, close
        FROM {sector_table}
        WHERE sector = ANY(%s)
          AND date >= %s
        ORDER BY date ASC, sector ASC
        """,
        (latest_sector["sector"].tolist(), start_date),
    )
    macro_frame = fetch_frame(
        settings,
        f"""
        SELECT date, oil, cpi, fed_rate, sp500
        FROM {macro_table}
        WHERE date >= %s
        ORDER BY date ASC
        """,
        (start_date,),
    )

    if company_frame.empty or sector_frame.empty or macro_frame.empty:
        raise LookupError("Not enough raw time series data is available to compute analytics.")

    company_frame["date"] = pd.to_datetime(company_frame["date"])
    sector_frame["date"] = pd.to_datetime(sector_frame["date"])
    macro_frame["date"] = pd.to_datetime(macro_frame["date"])

    company_returns = (
        company_frame.pivot_table(index="date", columns="ticker", values="close", aggfunc="last")
        .sort_index()
        .pct_change()
    )
    sector_returns = (
        sector_frame.pivot_table(index="date", columns="sector", values="close", aggfunc="last")
        .sort_index()
        .pct_change()
    )
    macro_returns = pd.DataFrame(
        {
            "oil": macro_frame.set_index("date")["oil"].sort_index().pct_change(),
            "cpi": macro_frame.set_index("date")["cpi"].sort_index().pct_change(),
            "fed_rate": macro_frame.set_index("date")["fed_rate"].sort_index().diff(),
            "sp500": macro_frame.set_index("date")["sp500"].sort_index().pct_change(),
        }
    )

    ordered_items = []
    for _, row in latest_sector.iterrows():
        ordered_items.append({"id": row["sector"], "label": row["sector"], "item_type": "sector"})
    for _, row in selected_companies.iterrows():
        ordered_items.append({"id": row["ticker"], "label": row["ticker"], "item_type": "company"})
    for macro_id, label in MACRO_LABELS.items():
        ordered_items.append({"id": macro_id, "label": label, "item_type": "macro"})

    ordered_ids = [item["id"] for item in ordered_items]
    returns = pd.concat([sector_returns, company_returns, macro_returns], axis=1).sort_index()
    returns = returns[[column for column in ordered_ids if column in returns.columns]]
    returns = returns.dropna(how="all")
    if len(returns.index) < 3:
        raise LookupError("Not enough aligned history is available to compute correlations.")

    return {
        "as_of_date": context["as_of_date"],
        "items": ordered_items,
        "returns": returns,
        "selected_companies": selected_companies,
        "latest_sector": latest_sector,
        "latest_clusters": context["latest_clusters"],
    }


def get_correlation_heatmap(
    settings: BackendSettings,
    sector: str | None,
    tickers: str | None,
    lookback_days: int,
) -> dict[str, Any]:
    dataset = _build_correlation_dataset(settings, sector, tickers, lookback_days)
    correlation = dataset["returns"].corr()
    matrix = [
        [_safe_float(correlation.loc[row["id"], col["id"]]) for col in dataset["items"]]
        for row in dataset["items"]
    ]
    return {
        "as_of_date": dataset["as_of_date"],
        "lookback_days": lookback_days,
        "items": dataset["items"],
        "matrix": matrix,
    }


def get_network_graph(
    settings: BackendSettings,
    sector: str | None,
    tickers: str | None,
    lookback_days: int,
    threshold: float,
) -> dict[str, Any]:
    dataset = _build_correlation_dataset(settings, sector, tickers, lookback_days)
    correlation = dataset["returns"].corr()

    sector_scores = dataset["latest_sector"].set_index("sector")["predicted_impact_score"].to_dict()
    company_scores = dataset["selected_companies"].set_index("ticker")["predicted_impact_score"].to_dict()
    company_sector_map = dataset["selected_companies"].set_index("ticker")["sector"].to_dict()
    cluster_map = {}
    if not dataset["latest_clusters"].empty:
        cluster_map = dataset["latest_clusters"].set_index("ticker")["cluster"].to_dict()

    nodes = []
    for item in dataset["items"]:
        if item["item_type"] == "sector":
            score = float(sector_scores.get(item["id"], 0.0))
            size = 28.0 + score * 0.45
            sector_name = item["id"]
            cluster = None
        elif item["item_type"] == "company":
            score = float(company_scores.get(item["id"], 0.0))
            size = 18.0 + score * 0.35
            sector_name = company_sector_map.get(item["id"])
            cluster = int(cluster_map[item["id"]]) if item["id"] in cluster_map else None
        else:
            score = None
            size = 18.0
            sector_name = None
            cluster = None
        nodes.append(
            {
                "id": item["id"],
                "label": item["label"],
                "node_type": item["item_type"],
                "sector": sector_name,
                "cluster": cluster,
                "score": _safe_float(score),
                "size": round(size, 2),
            }
        )

    edges = []
    item_ids = [item["id"] for item in dataset["items"]]
    for left_index, source in enumerate(item_ids):
        for right_index in range(left_index + 1, len(item_ids)):
            target = item_ids[right_index]
            weight = correlation.loc[source, target]
            if pd.isna(weight) or abs(float(weight)) < threshold:
                continue
            edges.append(
                {
                    "source": source,
                    "target": target,
                    "weight": round(float(weight), 4),
                    "sign": "positive" if float(weight) >= 0 else "negative",
                }
            )
    edges.sort(key=lambda edge: abs(edge["weight"]), reverse=True)

    return {
        "as_of_date": dataset["as_of_date"],
        "lookback_days": lookback_days,
        "threshold": threshold,
        "nodes": nodes,
        "edges": edges,
    }


def get_model_status(settings: BackendSettings, top_n: int = 10) -> dict[str, Any]:
    model_table = _schema_table(settings, settings.database.tables.model_registry_table)
    feature_table = _schema_table(settings, settings.database.tables.feature_importance_table)
    training_table = _schema_table(settings, settings.database.tables.training_runs_table)
    ingestion_table = _schema_table(settings, settings.database.tables.ingestion_runs_table)

    registry = fetch_one(settings, f"SELECT * FROM {model_table} ORDER BY generated_at DESC LIMIT 1")
    latest_training = fetch_one(settings, f"SELECT * FROM {training_table} ORDER BY finished_at DESC LIMIT 1")
    latest_ingestion = fetch_one(settings, f"SELECT * FROM {ingestion_table} ORDER BY finished_at DESC LIMIT 1")
    top_features = fetch_all(
        settings,
        f"""
        SELECT rank, feature, coefficient, importance
        FROM {feature_table}
        ORDER BY rank ASC
        LIMIT %s
        """,
        (top_n,),
    )

    return {
        "model_name": registry.get("model_name") if registry else None,
        "generated_at": registry.get("generated_at") if registry else None,
        "target_column": registry.get("target_column") if registry else None,
        "target_transform": registry.get("target_transform") if registry else None,
        "prediction_cap": registry.get("prediction_cap") if registry else None,
        "feature_count": registry.get("feature_count") if registry else None,
        "metrics": registry.get("metrics_json") if registry else {},
        "latest_training_run": _format_training_run(latest_training),
        "latest_ingestion_run": _format_ingestion_run(latest_ingestion),
        "top_features": top_features,
    }


def get_market_status(settings: BackendSettings) -> dict[str, Any]:
    refresh_table = _schema_table(settings, settings.database.tables.market_refresh_runs_table)
    company_current_table = _schema_table(settings, settings.database.tables.company_market_snapshot_current_table)
    sector_current_table = _schema_table(settings, settings.database.tables.sector_market_snapshot_current_table)
    macro_current_table = _schema_table(settings, settings.database.tables.macro_market_snapshot_current_table)

    latest_refresh = fetch_one(settings, f"SELECT * FROM {refresh_table} ORDER BY finished_at DESC LIMIT 1")
    company_snapshot = fetch_one(
        settings,
        f"SELECT MAX(snapshot_time) AS latest_snapshot_time, COUNT(*) AS snapshot_count FROM {company_current_table}",
    )
    sector_snapshot = fetch_one(
        settings,
        f"SELECT MAX(snapshot_time) AS latest_snapshot_time, COUNT(*) AS snapshot_count FROM {sector_current_table}",
    )
    macro_snapshot = fetch_one(
        settings,
        f"SELECT MAX(snapshot_time) AS latest_snapshot_time, COUNT(*) AS snapshot_count FROM {macro_current_table}",
    )

    return {
        "latest_market_refresh_run": _format_market_refresh_run(latest_refresh),
        "latest_company_snapshot_time": company_snapshot.get("latest_snapshot_time") if company_snapshot else None,
        "latest_sector_snapshot_time": sector_snapshot.get("latest_snapshot_time") if sector_snapshot else None,
        "latest_macro_snapshot_time": macro_snapshot.get("latest_snapshot_time") if macro_snapshot else None,
        "company_snapshot_count": int(company_snapshot.get("snapshot_count") or 0) if company_snapshot else 0,
        "sector_snapshot_count": int(sector_snapshot.get("snapshot_count") or 0) if sector_snapshot else 0,
        "macro_snapshot_count": int(macro_snapshot.get("snapshot_count") or 0) if macro_snapshot else 0,
    }


def _date_label(value: Any) -> str:
    return pd.Timestamp(value).strftime("%b %d")


def _normalize_to_score(series: pd.Series) -> pd.Series:
    values = series.astype(float)
    if values.empty:
        return values
    minimum = float(values.min())
    maximum = float(values.max())
    if maximum == minimum:
        return pd.Series([50.0] * len(values), index=values.index, dtype=float)
    return ((values - minimum) / (maximum - minimum) * 100.0).clip(lower=0.0, upper=100.0)


def _event_pulse_frame(settings: BackendSettings, start_date: Any, end_date: Any) -> pd.DataFrame:
    event_table = _schema_table(settings, settings.database.tables.event_table)
    frame = fetch_frame(
        settings,
        f"""
        SELECT date, severity
        FROM {event_table}
        WHERE date >= %s
          AND date <= %s
        ORDER BY date ASC
        """,
        (start_date, end_date),
    )

    full_range = pd.DataFrame({"date": pd.date_range(start=pd.Timestamp(start_date), end=pd.Timestamp(end_date), freq="D")})
    if frame.empty:
        full_range["pulse"] = 0.0
        return full_range

    frame["date"] = pd.to_datetime(frame["date"])
    daily = frame.groupby("date", as_index=False).agg(severity=("severity", "sum"))
    merged = full_range.merge(daily, on="date", how="left").fillna({"severity": 0.0})
    merged["pulse"] = _normalize_to_score(merged["severity"].rolling(window=5, min_periods=1).sum()).round(2)
    return merged[["date", "pulse"]]


def get_trend_series(
    settings: BackendSettings,
    mode: str,
    sector: str | None,
    ticker: str | None,
    macro_id: str | None,
    lookback_days: int,
) -> dict[str, Any]:
    normalized_mode = mode.lower()
    if normalized_mode not in {"sector", "company", "macro"}:
        raise LookupError(f"Unsupported trend mode '{mode}'.")

    if normalized_mode == "sector":
        if not sector:
            raise LookupError("A sector is required for sector trend mode.")

        sector_table = _schema_table(settings, settings.database.tables.sector_predictions_table)
        source_frame = fetch_frame(
            settings,
            f"""
            SELECT date, sector, predicted_impact_score
            FROM {sector_table}
            WHERE LOWER(sector) = LOWER(%s)
            ORDER BY date ASC
            """,
            (sector,),
        )
        if source_frame.empty:
            raise LookupError(f"No trend history is available for sector '{sector}'.")

        source_frame["date"] = pd.to_datetime(source_frame["date"])
        end_date = source_frame["date"].max()
        start_date = end_date - pd.Timedelta(days=lookback_days)
        source_frame = source_frame[source_frame["date"] >= start_date].copy()

        benchmark_frame = fetch_frame(
            settings,
            f"""
            SELECT date, AVG(predicted_impact_score) AS benchmark
            FROM {sector_table}
            WHERE date >= %s
            GROUP BY date
            ORDER BY date ASC
            """,
            (start_date.date(),),
        )
        benchmark_frame["date"] = pd.to_datetime(benchmark_frame["date"])

        pulse_frame = _event_pulse_frame(settings, start_date.date(), end_date.date())
        merged = source_frame.merge(benchmark_frame, on="date", how="left").merge(pulse_frame, on="date", how="left")
        source_id = sector.lower().replace(" ", "-")
        source_label = sector
        benchmark_label = "All sectors average"
        impact_series = merged["predicted_impact_score"]
        benchmark_series = merged["benchmark"].fillna(merged["predicted_impact_score"])
    elif normalized_mode == "company":
        if not ticker:
            raise LookupError("A ticker is required for company trend mode.")

        company_table = _schema_table(settings, settings.database.tables.company_predictions_table)
        source_frame = fetch_frame(
            settings,
            f"""
            SELECT date, ticker, company, sector, predicted_impact_score
            FROM {company_table}
            WHERE UPPER(ticker) = UPPER(%s)
            ORDER BY date ASC
            """,
            (ticker,),
        )
        if source_frame.empty:
            raise LookupError(f"No trend history is available for ticker '{ticker}'.")

        source_frame["date"] = pd.to_datetime(source_frame["date"])
        end_date = source_frame["date"].max()
        start_date = end_date - pd.Timedelta(days=lookback_days)
        source_frame = source_frame[source_frame["date"] >= start_date].copy()
        sector_name = sector or str(source_frame.iloc[-1]["sector"])

        sector_table = _schema_table(settings, settings.database.tables.sector_predictions_table)
        benchmark_frame = fetch_frame(
            settings,
            f"""
            SELECT date, predicted_impact_score AS benchmark
            FROM {sector_table}
            WHERE LOWER(sector) = LOWER(%s)
              AND date >= %s
            ORDER BY date ASC
            """,
            (sector_name, start_date.date()),
        )
        benchmark_frame["date"] = pd.to_datetime(benchmark_frame["date"])

        pulse_frame = _event_pulse_frame(settings, start_date.date(), end_date.date())
        merged = source_frame.merge(benchmark_frame, on="date", how="left").merge(pulse_frame, on="date", how="left")
        source_id = str(source_frame.iloc[-1]["ticker"]).upper()
        source_label = f"{source_frame.iloc[-1]['company']} ({source_id})"
        benchmark_label = f"{sector_name} sector"
        impact_series = merged["predicted_impact_score"]
        benchmark_series = merged["benchmark"].fillna(merged["predicted_impact_score"])
    else:
        macro_column = (macro_id or "oil").lower()
        if macro_column not in MACRO_LABELS:
            raise LookupError(f"Unsupported macro series '{macro_id}'.")

        macro_table = _schema_table(settings, settings.database.tables.macro_table)
        source_frame = fetch_frame(
            settings,
            f"""
            SELECT date, oil, cpi, fed_rate, sp500
            FROM {macro_table}
            ORDER BY date ASC
            """,
        )
        if source_frame.empty:
            raise LookupError("No macro history is available yet.")

        source_frame["date"] = pd.to_datetime(source_frame["date"])
        end_date = source_frame["date"].max()
        start_date = end_date - pd.Timedelta(days=lookback_days)
        source_frame = source_frame[source_frame["date"] >= start_date].copy()
        pulse_frame = _event_pulse_frame(settings, start_date.date(), end_date.date())

        if macro_column == "sp500":
            benchmark_raw = source_frame["sp500"].rolling(window=5, min_periods=1).mean()
            benchmark_label = "S&P 500 5-day mean"
        else:
            benchmark_raw = source_frame["sp500"]
            benchmark_label = "S&P 500 backdrop"

        merged = source_frame.merge(pulse_frame, on="date", how="left")
        impact_series = _normalize_to_score(merged[macro_column]).round(2)
        benchmark_series = _normalize_to_score(benchmark_raw).round(2)
        source_id = macro_column
        source_label = MACRO_LABELS[macro_column]

    merged["pulse"] = merged["pulse"].fillna(0.0)
    points = [
        {
            "date": row["date"].date(),
            "label": _date_label(row["date"]),
            "impact": round(float(impact), 2),
            "benchmark": round(float(benchmark), 2),
            "pulse": round(float(row["pulse"]), 2),
        }
        for (_, row), impact, benchmark in zip(
            merged.iterrows(),
            impact_series.tolist(),
            benchmark_series.tolist(),
            strict=False,
        )
    ]

    return {
        "as_of_date": end_date.date(),
        "lookback_days": lookback_days,
        "mode": normalized_mode,
        "source_id": source_id,
        "source_label": source_label,
        "benchmark_label": benchmark_label,
        "points": points,
    }


def get_event_timeline(settings: BackendSettings, limit: int = 6) -> dict[str, Any]:
    event_table = _schema_table(settings, settings.database.tables.event_table)
    rows = fetch_all(
        settings,
        f"""
        SELECT date, event_name, event_type, region, severity
        FROM {event_table}
        ORDER BY date DESC, severity DESC
        LIMIT %s
        """,
        (limit,),
    )

    if not rows:
        return {"as_of_date": None, "events": []}

    events = []
    for row in rows:
        region = row.get("region") or "Global"
        events.append(
            {
                "date": row["date"],
                "label": _date_label(row["date"]),
                "event_name": row["event_name"],
                "event_type": row["event_type"],
                "region": region,
                "severity": round(float(row["severity"]), 2),
                "synopsis": f"{row['event_type']} pressure centered in {region}.",
            }
        )

    return {
        "as_of_date": rows[0]["date"],
        "events": events,
    }
