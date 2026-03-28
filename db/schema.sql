CREATE TABLE IF NOT EXISTS public.company_prices (
    date DATE NOT NULL,
    ticker TEXT NOT NULL,
    company TEXT NOT NULL,
    sector TEXT NOT NULL,
    close DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (date, ticker)
);

CREATE TABLE IF NOT EXISTS public.sector_prices (
    date DATE NOT NULL,
    sector TEXT NOT NULL,
    sector_etf TEXT NOT NULL,
    close DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (date, sector)
);

CREATE TABLE IF NOT EXISTS public.macro_indicators (
    date DATE PRIMARY KEY,
    oil DOUBLE PRECISION NOT NULL,
    cpi DOUBLE PRECISION NOT NULL,
    fed_rate DOUBLE PRECISION NOT NULL,
    sp500 DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS public.market_events (
    date DATE NOT NULL,
    event_name TEXT NOT NULL,
    event_type TEXT NOT NULL,
    region TEXT,
    severity DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (date, event_name)
);

CREATE TABLE IF NOT EXISTS public.data_ingestion_runs (
    id BIGSERIAL PRIMARY KEY,
    trigger_source TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL,
    error_message TEXT,
    company_rows INTEGER,
    sector_rows INTEGER,
    macro_rows INTEGER,
    event_rows INTEGER,
    metadata_json JSONB
);

CREATE TABLE IF NOT EXISTS public.market_refresh_runs (
    id BIGSERIAL PRIMARY KEY,
    trigger_source TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL,
    error_message TEXT,
    company_rows INTEGER,
    sector_rows INTEGER,
    macro_rows INTEGER,
    metadata_json JSONB
);

CREATE TABLE IF NOT EXISTS public.ml_training_runs (
    id BIGSERIAL PRIMARY KEY,
    trigger_source TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL,
    finished_at TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL,
    error_message TEXT,
    target_column TEXT,
    train_rows INTEGER,
    validation_rows INTEGER,
    test_rows INTEGER,
    metrics_json JSONB,
    artifacts_dir TEXT
);

CREATE TABLE IF NOT EXISTS public.company_market_snapshots (
    snapshot_time TIMESTAMPTZ NOT NULL,
    market_date DATE,
    ticker TEXT NOT NULL,
    company TEXT NOT NULL,
    sector TEXT NOT NULL,
    price DOUBLE PRECISION NOT NULL,
    previous_close DOUBLE PRECISION,
    change_amount DOUBLE PRECISION,
    change_percent DOUBLE PRECISION,
    volume BIGINT,
    source TEXT NOT NULL,
    PRIMARY KEY (snapshot_time, ticker)
);

CREATE INDEX IF NOT EXISTS idx_company_market_snapshots_ticker_time
    ON public.company_market_snapshots (ticker, snapshot_time DESC);

CREATE TABLE IF NOT EXISTS public.sector_market_snapshots (
    snapshot_time TIMESTAMPTZ NOT NULL,
    market_date DATE,
    sector TEXT NOT NULL,
    sector_etf TEXT NOT NULL,
    price DOUBLE PRECISION NOT NULL,
    previous_close DOUBLE PRECISION,
    change_amount DOUBLE PRECISION,
    change_percent DOUBLE PRECISION,
    volume BIGINT,
    source TEXT NOT NULL,
    PRIMARY KEY (snapshot_time, sector)
);

CREATE INDEX IF NOT EXISTS idx_sector_market_snapshots_sector_time
    ON public.sector_market_snapshots (sector, snapshot_time DESC);

CREATE TABLE IF NOT EXISTS public.macro_market_snapshots (
    snapshot_time TIMESTAMPTZ NOT NULL,
    observation_date DATE,
    series_name TEXT NOT NULL,
    label TEXT NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    source TEXT NOT NULL,
    PRIMARY KEY (snapshot_time, series_name)
);

CREATE INDEX IF NOT EXISTS idx_macro_market_snapshots_series_time
    ON public.macro_market_snapshots (series_name, snapshot_time DESC);

CREATE TABLE IF NOT EXISTS public.company_market_snapshot_current (
    snapshot_time TIMESTAMPTZ NOT NULL,
    market_date DATE,
    ticker TEXT NOT NULL PRIMARY KEY,
    company TEXT NOT NULL,
    sector TEXT NOT NULL,
    price DOUBLE PRECISION NOT NULL,
    previous_close DOUBLE PRECISION,
    change_amount DOUBLE PRECISION,
    change_percent DOUBLE PRECISION,
    volume BIGINT,
    source TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS public.sector_market_snapshot_current (
    snapshot_time TIMESTAMPTZ NOT NULL,
    market_date DATE,
    sector TEXT NOT NULL PRIMARY KEY,
    sector_etf TEXT NOT NULL,
    price DOUBLE PRECISION NOT NULL,
    previous_close DOUBLE PRECISION,
    change_amount DOUBLE PRECISION,
    change_percent DOUBLE PRECISION,
    volume BIGINT,
    source TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS public.macro_market_snapshot_current (
    snapshot_time TIMESTAMPTZ NOT NULL,
    observation_date DATE,
    series_name TEXT NOT NULL PRIMARY KEY,
    label TEXT NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    source TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS public.company_predictions_current (
    generated_at TIMESTAMPTZ NOT NULL,
    date DATE NOT NULL,
    ticker TEXT NOT NULL,
    company TEXT NOT NULL,
    sector TEXT NOT NULL,
    sector_etf TEXT NOT NULL,
    target_value DOUBLE PRECISION NOT NULL,
    predicted_target DOUBLE PRECISION NOT NULL,
    actual_impact_score DOUBLE PRECISION NOT NULL,
    predicted_impact_score DOUBLE PRECISION NOT NULL,
    split TEXT NOT NULL,
    PRIMARY KEY (date, ticker)
);

CREATE INDEX IF NOT EXISTS idx_company_predictions_current_sector_date
    ON public.company_predictions_current (sector, date);

CREATE TABLE IF NOT EXISTS public.sector_predictions_current (
    generated_at TIMESTAMPTZ NOT NULL,
    date DATE NOT NULL,
    sector TEXT NOT NULL,
    sector_etf TEXT NOT NULL,
    split TEXT NOT NULL,
    actual_impact_score DOUBLE PRECISION NOT NULL,
    predicted_impact_score DOUBLE PRECISION NOT NULL,
    company_count INTEGER NOT NULL,
    PRIMARY KEY (date, sector)
);

CREATE INDEX IF NOT EXISTS idx_sector_predictions_current_date
    ON public.sector_predictions_current (date);

CREATE TABLE IF NOT EXISTS public.latest_company_snapshot (
    generated_at TIMESTAMPTZ NOT NULL,
    date DATE NOT NULL,
    ticker TEXT NOT NULL PRIMARY KEY,
    company TEXT NOT NULL,
    sector TEXT NOT NULL,
    sector_etf TEXT NOT NULL,
    target_value DOUBLE PRECISION NOT NULL,
    predicted_target DOUBLE PRECISION NOT NULL,
    actual_impact_score DOUBLE PRECISION NOT NULL,
    predicted_impact_score DOUBLE PRECISION NOT NULL,
    split TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS public.company_clusters_current (
    generated_at TIMESTAMPTZ NOT NULL,
    ticker TEXT NOT NULL PRIMARY KEY,
    company TEXT NOT NULL,
    sector TEXT NOT NULL,
    corr_with_oil DOUBLE PRECISION,
    corr_with_sp500 DOUBLE PRECISION,
    beta_to_sector DOUBLE PRECISION,
    beta_to_sp500 DOUBLE PRECISION,
    company_volatility_30d DOUBLE PRECISION,
    excess_return_vs_sector_7d DOUBLE PRECISION,
    average_target DOUBLE PRECISION,
    cluster INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS public.feature_importance_current (
    generated_at TIMESTAMPTZ NOT NULL,
    rank INTEGER NOT NULL,
    feature TEXT NOT NULL PRIMARY KEY,
    coefficient DOUBLE PRECISION NOT NULL,
    importance DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS public.ml_model_registry_current (
    model_name TEXT NOT NULL PRIMARY KEY,
    generated_at TIMESTAMPTZ NOT NULL,
    target_column TEXT NOT NULL,
    target_transform TEXT NOT NULL,
    prediction_cap DOUBLE PRECISION NOT NULL,
    feature_count INTEGER NOT NULL,
    feature_columns_json JSONB NOT NULL,
    metrics_json JSONB NOT NULL,
    impact_model_json JSONB NOT NULL,
    cluster_model_json JSONB NOT NULL,
    artifacts_dir TEXT NOT NULL
);
