from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from impact_dashboard.config import TrainingConfig
from impact_dashboard.db import replace_tables
from impact_dashboard.datasets import load_input_tables
from impact_dashboard.features import FeatureBundle, build_feature_bundle
from impact_dashboard.modeling import (
    KMeansModel,
    RidgeRegressor,
    StandardScaler,
    mae,
    r2_score,
    rmse,
    score_to_100,
    write_json,
)


@dataclass
class TrainingArtifacts:
    metrics: dict[str, dict[str, float]]
    rows: dict[str, int]
    target_column: str
    feature_columns: list[str]
    artifacts_dir: Path
    generated_at: datetime
    target_transform: str
    prediction_cap: float


def _target_transformations() -> dict[str, tuple]:
    return {
        "none": (
            lambda values: values,
            lambda values: np.clip(values, 0.0, None),
        ),
        "sqrt": (
            lambda values: np.sqrt(np.clip(values, 0.0, None)),
            lambda values: np.square(np.clip(values, 0.0, None)),
        ),
        "log1p": (
            lambda values: np.log1p(np.clip(values, 0.0, None)),
            lambda values: np.expm1(values).clip(min=0.0),
        ),
    }


def _time_based_split(frame: pd.DataFrame, config: TrainingConfig) -> dict[str, pd.DataFrame]:
    unique_dates = np.array(sorted(frame["date"].unique()))
    if len(unique_dates) < 10:
        raise ValueError("Need more unique dates to create train/validation/test splits.")

    train_idx = max(1, int(len(unique_dates) * config.split.train_fraction))
    validation_idx = max(train_idx + 1, int(len(unique_dates) * (config.split.train_fraction + config.split.validation_fraction)))
    validation_idx = min(validation_idx, len(unique_dates) - 1)

    train_cutoff = unique_dates[train_idx - 1]
    validation_cutoff = unique_dates[validation_idx - 1]

    train = frame[frame["date"] <= train_cutoff].copy()
    validation = frame[(frame["date"] > train_cutoff) & (frame["date"] <= validation_cutoff)].copy()
    test = frame[frame["date"] > validation_cutoff].copy()

    if train.empty or validation.empty or test.empty:
        raise ValueError("One of the time-based data splits is empty. Add more data or change split fractions.")

    return {"train": train, "validation": validation, "test": test}


def _evaluate_split(
    model: RidgeRegressor,
    scaler: StandardScaler,
    frame: pd.DataFrame,
    feature_columns: list[str],
    target_column: str,
    inverse_transform,
) -> dict[str, float]:
    x_values = scaler.transform(frame[feature_columns])
    y_true = frame[target_column].to_numpy(dtype=float)
    y_pred = inverse_transform(model.predict(x_values))
    return {
        "mae": mae(y_true, y_pred),
        "rmse": rmse(y_true, y_pred),
        "r2": r2_score(y_true, y_pred),
    }


def _build_cluster_frame(frame: pd.DataFrame, feature_bundle: FeatureBundle) -> pd.DataFrame:
    cluster_features = pd.DataFrame(
        {
            "ticker": frame["ticker"],
            "company": frame["company"],
            "sector": frame["sector"],
            "corr_with_oil": frame["corr_with_oil_30d"],
            "corr_with_sp500": frame["corr_with_sp500_30d"],
            "beta_to_sector": frame["beta_to_sector_30d"],
            "beta_to_sp500": frame["beta_to_sp500_30d"],
            "company_volatility_30d": frame["company_volatility_30d"],
            "excess_return_vs_sector_7d": frame["excess_return_vs_sector_7d"],
            feature_bundle.target_column: frame[feature_bundle.target_column],
        }
    )
    return (
        cluster_features.groupby(["ticker", "company", "sector"], as_index=False)
        .agg(
            corr_with_oil=("corr_with_oil", "mean"),
            corr_with_sp500=("corr_with_sp500", "mean"),
            beta_to_sector=("beta_to_sector", "mean"),
            beta_to_sp500=("beta_to_sp500", "mean"),
            company_volatility_30d=("company_volatility_30d", "mean"),
            excess_return_vs_sector_7d=("excess_return_vs_sector_7d", "mean"),
            average_target=(feature_bundle.target_column, "mean"),
        )
        .sort_values("ticker")
        .reset_index(drop=True)
    )


def _save_predictions(
    frame: pd.DataFrame,
    target_column: str,
    artifacts_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    company_columns = [
        "date",
        "ticker",
        "company",
        "sector",
        "sector_etf",
        "target_value",
        "predicted_target",
        "actual_impact_score",
        "predicted_impact_score",
        "split",
    ]
    company_predictions = (
        frame.rename(columns={target_column: "target_value"})[company_columns]
        .sort_values(["date", "sector", "ticker"])
        .reset_index(drop=True)
    )
    company_predictions.to_csv(artifacts_dir / "company_predictions.csv", index=False)

    sector_predictions = (
        company_predictions.groupby(["date", "sector", "sector_etf", "split"], as_index=False)
        .agg(
            actual_impact_score=("actual_impact_score", "mean"),
            predicted_impact_score=("predicted_impact_score", "mean"),
            company_count=("ticker", "nunique"),
        )
        .sort_values(["date", "sector"])
        .reset_index(drop=True)
    )
    sector_predictions.to_csv(artifacts_dir / "sector_predictions.csv", index=False)

    latest_snapshot_date = company_predictions["date"].max()
    latest_snapshot = company_predictions[company_predictions["date"] == latest_snapshot_date].copy()
    latest_snapshot.to_csv(artifacts_dir / "latest_snapshot.csv", index=False)
    return company_predictions, sector_predictions, latest_snapshot


def _persist_postgres_outputs(
    config: TrainingConfig,
    company_predictions: pd.DataFrame,
    sector_predictions: pd.DataFrame,
    latest_snapshot: pd.DataFrame,
    cluster_frame: pd.DataFrame,
    feature_importance: pd.DataFrame,
    model_payload: dict[str, object],
    cluster_payload: dict[str, object],
    metrics: dict[str, dict[str, float]],
    feature_columns: list[str],
    target_column: str,
    target_transform: str,
    prediction_cap: float,
    generated_at: datetime,
) -> None:
    if config.postgres is None:
        return

    generated_at_value = pd.Timestamp(generated_at)
    output_tables = config.postgres.tables

    company_predictions_db = company_predictions.copy()
    company_predictions_db.insert(0, "generated_at", generated_at_value)

    sector_predictions_db = sector_predictions.copy()
    sector_predictions_db.insert(0, "generated_at", generated_at_value)

    latest_snapshot_db = latest_snapshot.copy()
    latest_snapshot_db.insert(0, "generated_at", generated_at_value)

    cluster_frame_db = cluster_frame.copy()
    cluster_frame_db.insert(0, "generated_at", generated_at_value)

    feature_importance_db = feature_importance.copy().reset_index(drop=True)
    feature_importance_db.insert(0, "generated_at", generated_at_value)
    feature_importance_db.insert(1, "rank", feature_importance_db.index + 1)

    model_registry = pd.DataFrame(
        [
            {
                "model_name": "impact_model_current",
                "generated_at": generated_at_value,
                "target_column": target_column,
                "target_transform": target_transform,
                "prediction_cap": prediction_cap,
                "feature_count": len(feature_columns),
                "feature_columns_json": feature_columns,
                "metrics_json": metrics,
                "impact_model_json": model_payload,
                "cluster_model_json": cluster_payload,
                "artifacts_dir": str(config.artifacts_dir),
            }
        ]
    )

    replace_tables(
        config.postgres,
        {
            output_tables.company_predictions_table: company_predictions_db,
            output_tables.sector_predictions_table: sector_predictions_db,
            output_tables.latest_snapshot_table: latest_snapshot_db,
            output_tables.company_clusters_table: cluster_frame_db,
            output_tables.feature_importance_table: feature_importance_db,
            output_tables.model_registry_table: model_registry,
        },
    )


def run_training(config: TrainingConfig) -> TrainingArtifacts:
    config.artifacts_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc)

    tables = load_input_tables(config)
    feature_bundle = build_feature_bundle(tables, config.features)
    frame = feature_bundle.frame.copy()

    splits = _time_based_split(frame, config)
    feature_columns = feature_bundle.feature_columns
    target_column = feature_bundle.target_column

    scaler = StandardScaler.fit(splits["train"], feature_columns)
    x_train = scaler.transform(splits["train"][feature_columns])
    y_train = splits["train"][target_column].to_numpy(dtype=float)
    x_validation = scaler.transform(splits["validation"][feature_columns])
    y_validation = splits["validation"][target_column].to_numpy(dtype=float)

    best_model: RidgeRegressor | None = None
    best_transform_name = "none"
    best_inverse_transform = _target_transformations()["none"][1]
    best_validation_rmse = float("inf")

    for transform_name, (forward_transform, inverse_transform) in _target_transformations().items():
        transformed_target = forward_transform(y_train)
        candidate_model = RidgeRegressor.fit(x_train, transformed_target, feature_columns, config.model.alpha)
        validation_prediction = inverse_transform(candidate_model.predict(x_validation))
        validation_rmse = rmse(y_validation, validation_prediction)
        if validation_rmse < best_validation_rmse:
            best_validation_rmse = validation_rmse
            best_model = candidate_model
            best_transform_name = transform_name
            best_inverse_transform = inverse_transform

    if best_model is None:
        raise RuntimeError("Model selection failed to produce a trained model.")

    model = best_model

    metrics = {
        split_name: _evaluate_split(
            model,
            scaler,
            split_frame,
            feature_columns,
            target_column,
            best_inverse_transform,
        )
        for split_name, split_frame in splits.items()
    }

    frame["split"] = "train"
    validation_mask = frame["date"].isin(splits["validation"]["date"])
    test_mask = frame["date"].isin(splits["test"]["date"])
    frame.loc[validation_mask, "split"] = "validation"
    frame.loc[test_mask, "split"] = "test"

    x_all = scaler.transform(frame[feature_columns])
    frame["predicted_target"] = best_inverse_transform(model.predict(x_all))
    prediction_cap = float(splits["train"][target_column].quantile(0.95))
    frame["actual_impact_score"] = score_to_100(frame[target_column].to_numpy(dtype=float), prediction_cap)
    frame["predicted_impact_score"] = score_to_100(frame["predicted_target"].clip(lower=0.0).to_numpy(dtype=float), prediction_cap)

    cluster_frame = _build_cluster_frame(frame, feature_bundle)
    cluster_features = [
        "corr_with_oil",
        "corr_with_sp500",
        "beta_to_sector",
        "beta_to_sp500",
        "company_volatility_30d",
        "excess_return_vs_sector_7d",
        "average_target",
    ]
    cluster_scaler = StandardScaler.fit(cluster_frame, cluster_features)
    cluster_x = cluster_scaler.transform(cluster_frame[cluster_features])
    kmeans, cluster_labels = KMeansModel.fit(
        x_values=cluster_x,
        feature_names=cluster_features,
        n_clusters=config.cluster.n_clusters,
        seed=config.seed,
        max_iter=config.cluster.max_iter,
    )
    cluster_frame["cluster"] = cluster_labels
    cluster_frame.to_csv(config.artifacts_dir / "company_clusters.csv", index=False)

    model_payload = {
        "target_column": target_column,
        "prediction_cap": prediction_cap,
        "target_transform": best_transform_name,
        "scaler": scaler.to_dict(),
        "model": model.to_dict(),
    }
    cluster_payload = {"scaler": cluster_scaler.to_dict(), "model": kmeans.to_dict()}
    write_json(config.artifacts_dir / "impact_model.json", model_payload)
    write_json(config.artifacts_dir / "cluster_model.json", cluster_payload)
    write_json(
        config.artifacts_dir / "training_metrics.json",
        {
            "metrics": metrics,
            "rows": {name: int(len(split_frame)) for name, split_frame in splits.items()},
            "feature_columns": feature_columns,
            "target_column": target_column,
        },
    )
    feature_importance = model.feature_importance()
    feature_importance.to_csv(config.artifacts_dir / "feature_importance.csv", index=False)
    company_predictions, sector_predictions, latest_snapshot = _save_predictions(frame, target_column, config.artifacts_dir)
    _persist_postgres_outputs(
        config=config,
        company_predictions=company_predictions,
        sector_predictions=sector_predictions,
        latest_snapshot=latest_snapshot,
        cluster_frame=cluster_frame,
        feature_importance=feature_importance,
        model_payload=model_payload,
        cluster_payload=cluster_payload,
        metrics=metrics,
        feature_columns=feature_columns,
        target_column=target_column,
        target_transform=best_transform_name,
        prediction_cap=prediction_cap,
        generated_at=generated_at,
    )

    return TrainingArtifacts(
        metrics=metrics,
        rows={name: int(len(split_frame)) for name, split_frame in splits.items()},
        target_column=target_column,
        feature_columns=feature_columns,
        artifacts_dir=config.artifacts_dir,
        generated_at=generated_at,
        target_transform=best_transform_name,
        prediction_cap=prediction_cap,
    )
