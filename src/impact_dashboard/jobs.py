from __future__ import annotations

from datetime import datetime, timezone

from impact_dashboard.config import TrainingConfig
from impact_dashboard.db import log_ingestion_run, log_market_refresh_run, log_training_run
from impact_dashboard.ingest import IngestionArtifacts, run_ingestion
from impact_dashboard.market_refresh import MarketRefreshArtifacts, run_market_refresh
from impact_dashboard.pipeline import TrainingArtifacts, run_training


def run_market_refresh_job(config: TrainingConfig, trigger_source: str) -> MarketRefreshArtifacts:
    started_at = datetime.now(timezone.utc)
    try:
        artifacts = run_market_refresh(config)
        if config.postgres is not None:
            log_market_refresh_run(
                config.postgres,
                trigger_source=trigger_source,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc),
                status="succeeded",
                row_counts=artifacts.row_counts,
                metadata=artifacts.metadata,
            )
        return artifacts
    except Exception as exc:
        if config.postgres is not None:
            try:
                log_market_refresh_run(
                    config.postgres,
                    trigger_source=trigger_source,
                    started_at=started_at,
                    finished_at=datetime.now(timezone.utc),
                    status="failed",
                    row_counts=None,
                    metadata=None,
                    error_message=str(exc),
                )
            except Exception:
                pass
        raise


def run_ingestion_job(config: TrainingConfig, trigger_source: str) -> IngestionArtifacts:
    started_at = datetime.now(timezone.utc)
    try:
        artifacts = run_ingestion(config)
        if config.postgres is not None:
            log_ingestion_run(
                config.postgres,
                trigger_source=trigger_source,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc),
                status="succeeded",
                row_counts=artifacts.row_counts,
                metadata=artifacts.metadata,
            )
        return artifacts
    except Exception as exc:
        if config.postgres is not None:
            try:
                log_ingestion_run(
                    config.postgres,
                    trigger_source=trigger_source,
                    started_at=started_at,
                    finished_at=datetime.now(timezone.utc),
                    status="failed",
                    row_counts=None,
                    metadata=None,
                    error_message=str(exc),
                )
            except Exception:
                pass
        raise


def run_training_job(config: TrainingConfig, trigger_source: str) -> TrainingArtifacts:
    started_at = datetime.now(timezone.utc)
    try:
        artifacts = run_training(config)
        if config.postgres is not None:
            log_training_run(
                config.postgres,
                trigger_source=trigger_source,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc),
                status="succeeded",
                artifacts_dir=str(artifacts.artifacts_dir),
                metrics=artifacts.metrics,
                rows=artifacts.rows,
                target_column=artifacts.target_column,
            )
        return artifacts
    except Exception as exc:
        if config.postgres is not None:
            try:
                log_training_run(
                    config.postgres,
                    trigger_source=trigger_source,
                    started_at=started_at,
                    finished_at=datetime.now(timezone.utc),
                    status="failed",
                    artifacts_dir=str(config.artifacts_dir),
                    metrics=None,
                    rows=None,
                    target_column=None,
                    error_message=str(exc),
                )
            except Exception:
                pass
        raise
