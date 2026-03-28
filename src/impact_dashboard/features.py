from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from impact_dashboard.config import FeatureConfig
from impact_dashboard.datasets import InputTables


@dataclass
class FeatureBundle:
    frame: pd.DataFrame
    feature_columns: list[str]
    target_column: str


def _add_return_features(
    frame: pd.DataFrame,
    group_col: str,
    close_col: str,
    prefix: str,
    windows: list[int],
) -> pd.DataFrame:
    result = frame.copy()
    grouped_close = result.groupby(group_col)[close_col]
    for window in windows:
        result[f"{prefix}_return_{window}d"] = grouped_close.pct_change(window)
    return result


def _add_volatility_features(
    frame: pd.DataFrame,
    group_col: str,
    base_return_col: str,
    prefix: str,
    windows: list[int],
) -> pd.DataFrame:
    result = frame.copy()
    for window in windows:
        result[f"{prefix}_volatility_{window}d"] = result.groupby(group_col)[base_return_col].transform(
            lambda series, width=window: series.rolling(width).std()
        )
    return result


def _add_moving_average_gap_features(
    frame: pd.DataFrame,
    group_col: str,
    close_col: str,
    prefix: str,
    windows: list[int],
) -> pd.DataFrame:
    result = frame.copy()
    for window in windows:
        rolling_mean = result.groupby(group_col)[close_col].transform(
            lambda series, width=window: series.rolling(width).mean()
        )
        result[f"{prefix}_ma_gap_{window}d"] = result[close_col] / rolling_mean - 1.0
    return result


def _rolling_relation(
    frame: pd.DataFrame,
    group_col: str,
    left_col: str,
    right_col: str,
    window: int,
    mode: str,
) -> pd.Series:
    pieces: list[pd.Series] = []
    for _, group in frame.groupby(group_col, sort=False):
        if mode == "corr":
            values = group[left_col].rolling(window).corr(group[right_col])
        elif mode == "beta":
            covariance = group[left_col].rolling(window).cov(group[right_col])
            variance = group[right_col].rolling(window).var()
            values = covariance / variance.replace(0.0, np.nan)
        else:
            raise ValueError(f"Unsupported rolling relation mode: {mode}")
        pieces.append(values)
    return pd.concat(pieces).sort_index()


def _build_event_features(all_dates: pd.Series, event_frame: pd.DataFrame) -> pd.DataFrame:
    calendar = pd.DataFrame({"date": pd.Series(sorted(all_dates.unique()))})
    event_daily = (
        event_frame.groupby("date", as_index=False)
        .agg(
            event_count=("event_name", "count"),
            event_severity_sum=("severity", "sum"),
            event_severity_max=("severity", "max"),
        )
        .sort_values("date")
    )
    calendar = calendar.merge(event_daily, on="date", how="left")
    calendar[["event_count", "event_severity_sum", "event_severity_max"]] = calendar[
        ["event_count", "event_severity_sum", "event_severity_max"]
    ].fillna(0.0)
    calendar["has_event"] = (calendar["event_count"] > 0).astype(int)

    last_event_date = calendar["date"].where(calendar["has_event"] == 1).ffill()
    days_since_last_event = (calendar["date"] - last_event_date).dt.days
    calendar["days_since_last_event"] = days_since_last_event.fillna(999.0).astype(float)
    calendar["event_count_7d"] = calendar["event_count"].rolling(7, min_periods=1).sum()
    calendar["event_severity_7d"] = calendar["event_severity_sum"].rolling(7, min_periods=1).sum()
    calendar["event_severity_decay"] = calendar["event_severity_7d"] / (calendar["days_since_last_event"] + 1.0)
    return calendar


def _engineer_sector_features(sector: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
    result = sector.copy().sort_values(["sector", "date"]).reset_index(drop=True)
    result = _add_return_features(result, "sector", "close", "sector", config.return_windows)
    result = _add_volatility_features(result, "sector", "sector_return_1d", "sector", config.volatility_windows)
    result = _add_moving_average_gap_features(result, "sector", "close", "sector", config.moving_average_windows)
    horizon = config.target_horizon
    result[f"sector_future_return_{horizon}d"] = (
        result.groupby("sector")["close"].shift(-horizon) / result["close"] - 1.0
    )
    return result


def _engineer_company_features(company: pd.DataFrame, config: FeatureConfig) -> pd.DataFrame:
    result = company.copy().sort_values(["ticker", "date"]).reset_index(drop=True)
    result = _add_return_features(result, "ticker", "close", "company", config.return_windows)
    result = _add_volatility_features(result, "ticker", "company_return_1d", "company", config.volatility_windows)
    result = _add_moving_average_gap_features(result, "ticker", "close", "company", config.moving_average_windows)
    horizon = config.target_horizon
    result[f"company_future_return_{horizon}d"] = (
        result.groupby("ticker")["close"].shift(-horizon) / result["close"] - 1.0
    )
    return result


def _engineer_macro_features(macro: pd.DataFrame) -> pd.DataFrame:
    result = macro.copy().sort_values("date").reset_index(drop=True)
    result["oil_return_1d"] = result["oil"].pct_change(1)
    result["oil_return_7d"] = result["oil"].pct_change(7)
    result["sp500_return_1d"] = result["sp500"].pct_change(1)
    result["sp500_return_7d"] = result["sp500"].pct_change(7)
    result["fed_rate_change_1d"] = result["fed_rate"].diff(1)
    result["fed_rate_change_7d"] = result["fed_rate"].diff(7)
    result["cpi_change_30d"] = result["cpi"].pct_change(30)
    return result


def build_feature_bundle(tables: InputTables, config: FeatureConfig) -> FeatureBundle:
    company = _engineer_company_features(tables.company, config)
    sector = _engineer_sector_features(tables.sector, config)
    macro = _engineer_macro_features(tables.macro)
    event_features = _build_event_features(tables.macro["date"], tables.event)

    sector_feature_columns = [
        "date",
        "sector",
        "sector_etf",
        "sector_return_1d",
        "sector_return_3d",
        "sector_return_7d",
        "sector_volatility_7d",
        "sector_volatility_30d",
        "sector_ma_gap_7d",
        "sector_ma_gap_30d",
        f"sector_future_return_{config.target_horizon}d",
    ]
    frame = company.merge(sector[sector_feature_columns], on=["date", "sector"], how="left")
    frame = frame.merge(macro, on="date", how="left")
    frame = frame.merge(event_features, on="date", how="left")
    frame = frame.sort_values(["ticker", "date"]).reset_index(drop=True)

    for window in config.return_windows:
        frame[f"excess_return_vs_sector_{window}d"] = (
            frame[f"company_return_{window}d"] - frame[f"sector_return_{window}d"]
        )
        frame[f"abs_company_return_{window}d"] = frame[f"company_return_{window}d"].abs()
        frame[f"abs_sector_return_{window}d"] = frame[f"sector_return_{window}d"].abs()
        frame[f"abs_excess_return_vs_sector_{window}d"] = frame[f"excess_return_vs_sector_{window}d"].abs()

    frame["excess_return_vs_sp500_1d"] = frame["company_return_1d"] - frame["sp500_return_1d"]
    frame["excess_return_vs_sp500_7d"] = frame["company_return_7d"] - frame["sp500_return_7d"]
    frame["abs_excess_return_vs_sp500_1d"] = frame["excess_return_vs_sp500_1d"].abs()
    frame["abs_excess_return_vs_sp500_7d"] = frame["excess_return_vs_sp500_7d"].abs()
    frame["abs_oil_return_1d"] = frame["oil_return_1d"].abs()
    frame["abs_oil_return_7d"] = frame["oil_return_7d"].abs()
    frame["abs_sp500_return_1d"] = frame["sp500_return_1d"].abs()
    frame["abs_sp500_return_7d"] = frame["sp500_return_7d"].abs()

    frame[f"corr_with_oil_{config.correlation_window}d"] = _rolling_relation(
        frame,
        "ticker",
        "company_return_1d",
        "oil_return_1d",
        config.correlation_window,
        "corr",
    )
    frame[f"corr_with_sp500_{config.correlation_window}d"] = _rolling_relation(
        frame,
        "ticker",
        "company_return_1d",
        "sp500_return_1d",
        config.correlation_window,
        "corr",
    )
    frame[f"corr_with_sector_{config.correlation_window}d"] = _rolling_relation(
        frame,
        "ticker",
        "company_return_1d",
        "sector_return_1d",
        config.correlation_window,
        "corr",
    )
    frame[f"beta_to_sector_{config.beta_window}d"] = _rolling_relation(
        frame,
        "ticker",
        "company_return_1d",
        "sector_return_1d",
        config.beta_window,
        "beta",
    )
    frame[f"beta_to_sp500_{config.beta_window}d"] = _rolling_relation(
        frame,
        "ticker",
        "company_return_1d",
        "sp500_return_1d",
        config.beta_window,
        "beta",
    )

    target_column = f"target_abs_abnormal_return_{config.target_horizon}d"
    frame[target_column] = (
        frame[f"company_future_return_{config.target_horizon}d"] - frame[f"sector_future_return_{config.target_horizon}d"]
    ).abs()

    sector_dummies = pd.get_dummies(frame["sector"], prefix="sector").astype(int)
    frame = pd.concat([frame, sector_dummies], axis=1)

    feature_columns = [
        "company_return_1d",
        "company_return_3d",
        "company_return_7d",
        "abs_company_return_1d",
        "abs_company_return_3d",
        "abs_company_return_7d",
        "company_volatility_7d",
        "company_volatility_30d",
        "company_ma_gap_7d",
        "company_ma_gap_30d",
        "sector_return_1d",
        "sector_return_3d",
        "sector_return_7d",
        "abs_sector_return_1d",
        "abs_sector_return_3d",
        "abs_sector_return_7d",
        "sector_volatility_7d",
        "sector_volatility_30d",
        "sector_ma_gap_7d",
        "sector_ma_gap_30d",
        "excess_return_vs_sector_1d",
        "excess_return_vs_sector_3d",
        "excess_return_vs_sector_7d",
        "abs_excess_return_vs_sector_1d",
        "abs_excess_return_vs_sector_3d",
        "abs_excess_return_vs_sector_7d",
        "excess_return_vs_sp500_1d",
        "excess_return_vs_sp500_7d",
        "abs_excess_return_vs_sp500_1d",
        "abs_excess_return_vs_sp500_7d",
        "oil_return_1d",
        "oil_return_7d",
        "abs_oil_return_1d",
        "abs_oil_return_7d",
        "sp500_return_1d",
        "sp500_return_7d",
        "abs_sp500_return_1d",
        "abs_sp500_return_7d",
        "fed_rate_change_1d",
        "fed_rate_change_7d",
        "cpi_change_30d",
        f"corr_with_oil_{config.correlation_window}d",
        f"corr_with_sp500_{config.correlation_window}d",
        f"corr_with_sector_{config.correlation_window}d",
        f"beta_to_sector_{config.beta_window}d",
        f"beta_to_sp500_{config.beta_window}d",
        "event_count_7d",
        "event_severity_7d",
        "days_since_last_event",
        "event_severity_decay",
    ]
    feature_columns.extend(sorted(sector_dummies.columns.tolist()))

    required_columns = feature_columns + [target_column]
    frame = frame.dropna(subset=required_columns).reset_index(drop=True)

    if len(frame) == 0:
        raise ValueError(
            "Feature engineering produced an empty training set. "
            "Check that your input data has enough history for the configured rolling windows."
        )

    return FeatureBundle(frame=frame, feature_columns=feature_columns, target_column=target_column)
