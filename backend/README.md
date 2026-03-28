# Backend

This FastAPI app exposes the data needed by the dashboard frontend.

It reads directly from the Postgres tables produced by the ingestion and training pipeline:

- `company_predictions_current`
- `sector_predictions_current`
- `latest_company_snapshot`
- `company_clusters_current`
- `company_market_snapshot_current`
- `sector_market_snapshot_current`
- `macro_market_snapshot_current`
- `feature_importance_current`
- `ml_model_registry_current`
- `ml_training_runs`
- `data_ingestion_runs`
- `market_refresh_runs`
- raw price tables for correlation and network views

## Install

```bash
pip3 install -r requirements.txt
```

## Run

From inside the `backend/` folder:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The backend loads DB settings from [config.yaml](/Users/mohit/Desktop/Datathon_Project/backend/config.yaml) by default.

If you want to point it at a different config file:

```bash
export BACKEND_CONFIG=/absolute/path/to/config.yaml
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Main Endpoints

- `GET /health`
- `GET /api/sectors/overview`
- `GET /api/sectors/{sector}/companies`
- `GET /api/correlations/heatmap`
- `GET /api/network`
- `GET /api/trends/series`
- `GET /api/events/timeline`
- `GET /api/market/status`
- `GET /api/model/status`
