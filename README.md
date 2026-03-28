# Event Impact Explorer

This repo is being built in three phases:

1. Model training
2. Backend serving layer
3. Frontend dashboard

Phase 1 is now implemented as a database-first training pipeline for a sector/company impact model.

## Current Training Scope

The trainer expects four daily tables in PostgreSQL:

- `company_prices`: `date`, `ticker`, `company`, `sector`, `close`
- `sector_prices`: `date`, `sector`, `sector_etf`, `close`
- `macro_indicators`: `date`, `oil`, `cpi`, `fed_rate`, `sp500`
- `market_events`: `date`, `event_name`, `event_type`, `severity`

The current supervised target is:

- `target_abs_abnormal_return_3d`
- Defined as the absolute 3-day forward company return minus the 3-day forward sector return

The current unsupervised layer clusters companies by behavior using oil sensitivity, market sensitivity, beta, volatility, and realized impact.

## What The Trainer Produces

Running the trainer now refreshes the current model output tables in PostgreSQL and also writes file artifacts into `artifacts/model_postgres/`:

- `impact_model.json`: baseline regression model bundle
- `cluster_model.json`: K-Means cluster bundle
- `training_metrics.json`: split metrics and feature list
- `company_predictions.csv`: company-level actual vs predicted impact
- `sector_predictions.csv`: sector-level aggregated scores
- `latest_snapshot.csv`: most recent daily snapshot for the UI/backend
- `company_clusters.csv`: ticker-to-cluster mapping
- `feature_importance.csv`: model coefficients ranked by magnitude

The Postgres output tables are:

- `data_ingestion_runs`
- `market_refresh_runs`
- `company_predictions_current`
- `sector_predictions_current`
- `latest_company_snapshot`
- `company_clusters_current`
- `feature_importance_current`
- `ml_model_registry_current`
- `company_market_snapshots`
- `sector_market_snapshots`
- `macro_market_snapshots`
- `company_market_snapshot_current`
- `sector_market_snapshot_current`
- `macro_market_snapshot_current`
- `ml_training_runs`

These database tables are now the primary contract for the backend phase. The files are secondary debugging/export artifacts.

## Run It

Install the Python dependencies:

```bash
pip3 install -r requirements.txt
```

Generate sample data for local seeding:

```bash
PYTHONPATH=src python3 -m impact_dashboard.sample_data --output data/raw
```

Initialize PostgreSQL and seed it from the sample CSV files:

```bash
PYTHONPATH=src python3 -m impact_dashboard.seed_postgres \
  --config configs/training.yaml \
  --source-dir data/raw
```

Run a one-shot ingestion sync into PostgreSQL:

```bash
PYTHONPATH=src python3 -m impact_dashboard.ingest \
  --config configs/training.yaml \
  --trigger-source manual
```

Run a one-shot hourly market refresh into PostgreSQL:

```bash
PYTHONPATH=src python3 -m impact_dashboard.market_refresh \
  --config configs/training.yaml \
  --trigger-source manual
```

Train the model from PostgreSQL:

```bash
PYTHONPATH=src python3 -m impact_dashboard.train --config configs/training.yaml --trigger-source manual
```

## PostgreSQL Mode

The primary Postgres-backed config is [training.yaml](/Users/mohit/Desktop/Datathon_Project/configs/training.yaml).

Use [db/schema.sql](/Users/mohit/Desktop/Datathon_Project/db/schema.sql) for the source and output tables, and [.env.example](/Users/mohit/Desktop/Datathon_Project/.env.example) for the DB/API env var shape.

Set the password:

```bash
export IMPACT_DB_PASSWORD=your-password
export ALPHA_VANTAGE_API_KEY=your-alpha-vantage-key
export FRED_API_KEY=your-fred-key
```

If you want a second sample config instead of the main one, use [training.postgres.example.yaml](/Users/mohit/Desktop/Datathon_Project/configs/training.postgres.example.yaml).

Apply the schema and seed the tables from local CSVs:

```bash
PYTHONPATH=src python3 -m impact_dashboard.seed_postgres \
  --config configs/training.yaml \
  --source-dir data/raw
```

Run ingestion manually:

```bash
PYTHONPATH=src python3 -m impact_dashboard.ingest \
  --config configs/training.yaml \
  --trigger-source manual
```

Run an hourly market refresh manually:

```bash
PYTHONPATH=src python3 -m impact_dashboard.market_refresh \
  --config configs/training.yaml \
  --trigger-source manual
```

Train directly from PostgreSQL:

```bash
PYTHONPATH=src python3 -m impact_dashboard.train \
  --config configs/training.yaml \
  --trigger-source manual
```

The optional CSV config is now only for local fallback/testing:

```bash
PYTHONPATH=src python3 -m impact_dashboard.train \
  --config configs/training.local.csv.yaml \
  --trigger-source local_test
```

## Unified Scheduler

The project now includes a built-in scheduler entrypoint in [scheduler.py](/Users/mohit/Desktop/Datathon_Project/src/impact_dashboard/scheduler.py).

It reads both the `market_refresh` block and the `schedule` block from the config, so one process handles:

1. hourly market snapshot refreshes
2. daily ingestion + retraining

The default example is:

- timezone: `America/New_York`
- market refresh: every hour at `:05`
- time: `18:00`

Start the scheduler:

```bash
PYTHONPATH=src python3 -m impact_dashboard.scheduler \
  --config configs/training.yaml
```

Every scheduled run now does this in order:

1. every hour: fetch latest market/macro values and refresh the `*_market_snapshot_current` tables
2. every day at `18:00`: fetch fresh daily data into the raw tables
3. retrain from Postgres
4. refresh the current model output tables

It logs:

- hourly refreshes into `market_refresh_runs`
- ingestion into `data_ingestion_runs`
- training into `ml_training_runs`

## Hourly Market Refresh

The project still includes a separate hourly-only entrypoint in [market_scheduler.py](/Users/mohit/Desktop/Datathon_Project/src/impact_dashboard/market_scheduler.py) if you want only the market refresh without the daily retraining scheduler.

It reads the `market_refresh` block from the config and refreshes current market snapshots on an hourly cadence. The default config is:

- enabled: `true`
- interval: every `1` hour
- minute offset: `5`

Start the hourly-only market scheduler:

```bash
PYTHONPATH=src python3 -m impact_dashboard.market_scheduler \
  --config configs/training.yaml
```

Every hourly run does this:

1. fetch latest company and sector quotes
2. fetch latest macro values
3. append those rows into the historical market snapshot tables
4. replace the `*_current` snapshot tables

This layer is separate from daily retraining, so the backend can show fresher market data without retraining the ML model every hour.

The tracked market universe is defined in [training.yaml](/Users/mohit/Desktop/Datathon_Project/configs/training.yaml):

- sector ETFs: `XLE`, `XLF`, `XLV`, `XLI`, `XLK`
- companies: `XOM`, `CVX`, `SLB`, `JPM`, `GS`, `BAC`, `UNH`, `JNJ`, `PFE`, `LMT`, `RTX`, `CAT`, `AAPL`, `MSFT`, `NVDA`
- macro series from FRED: `DCOILBRENTEU`, `CPIAUCSL`, `FEDFUNDS`, `SP500`

The scheduled training log includes:

- trigger source
- start/end timestamps
- run status
- train/validation/test row counts
- metrics JSON
- artifact directory

## Training Notes

- The current model is a baseline ridge regressor with time-based train/validation/test splits.
- The feature set includes momentum, rolling volatility, relative return, rolling correlation, beta, event recency, and sector identity.
- PostgreSQL is now the primary source and sink for the training pipeline.
- Fresh market prices are pulled from Alpha Vantage and macro series are pulled from FRED during ingestion.
- CSVs remain only as import/export utilities for local development or first-time DB seeding.
- The baseline is deliberately simple so we can wire the rest of the product first, then upgrade the model to tree-based methods once real market/API data is in place.

## Backend

A separate FastAPI backend now lives in [backend](/Users/mohit/Desktop/Datathon_Project/backend).

Install backend dependencies:

```bash
pip3 install -r backend/requirements.txt
```

Run the API from the project root:

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Main endpoints:

- `GET /health`
- `GET /api/sectors/overview`
- `GET /api/sectors/{sector}/companies`
- `GET /api/correlations/heatmap`
- `GET /api/network`
- `GET /api/market/status`
- `GET /api/model/status`
