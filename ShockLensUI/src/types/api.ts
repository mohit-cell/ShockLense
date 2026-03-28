export type SectorOverviewApiResponse = {
  generated_at?: string | null;
  as_of_date: string;
  market_snapshot_time?: string | null;
  sectors: Array<{
    date: string;
    sector: string;
    sector_etf: string;
    split: string;
    actual_impact_score: number;
    predicted_impact_score: number;
    company_count: number;
    market_snapshot_time?: string | null;
    market_date?: string | null;
    market_price?: number | null;
    market_previous_close?: number | null;
    market_change_amount?: number | null;
    market_change_percent?: number | null;
    market_volume?: number | null;
  }>;
};

export type SectorCompaniesApiResponse = {
  generated_at?: string | null;
  as_of_date: string;
  sector: string;
  market_snapshot_time?: string | null;
  companies: Array<{
    ticker: string;
    company: string;
    sector: string;
    sector_etf: string;
    split: string;
    target_value: number;
    predicted_target: number;
    actual_impact_score: number;
    predicted_impact_score: number;
    cluster?: number | null;
    corr_with_oil?: number | null;
    corr_with_sp500?: number | null;
    beta_to_sector?: number | null;
    beta_to_sp500?: number | null;
    company_volatility_30d?: number | null;
    excess_return_vs_sector_7d?: number | null;
    average_target?: number | null;
    market_snapshot_time?: string | null;
    market_date?: string | null;
    market_price?: number | null;
    market_previous_close?: number | null;
    market_change_amount?: number | null;
    market_change_percent?: number | null;
    market_volume?: number | null;
  }>;
};

export type HeatmapApiResponse = {
  as_of_date?: string | null;
  lookback_days: number;
  items: Array<{ id: string; label: string; item_type: string }>;
  matrix: Array<Array<number | null>>;
};

export type NetworkApiResponse = {
  as_of_date?: string | null;
  lookback_days: number;
  threshold: number;
  nodes: Array<{
    id: string;
    label: string;
    node_type: string;
    sector?: string | null;
    cluster?: number | null;
    score?: number | null;
    size: number;
  }>;
  edges: Array<{
    source: string;
    target: string;
    weight: number;
    sign: string;
  }>;
};

export type TrendApiResponse = {
  as_of_date?: string | null;
  lookback_days: number;
  mode: string;
  source_id: string;
  source_label: string;
  benchmark_label: string;
  points: Array<{
    date: string;
    label: string;
    impact: number;
    benchmark: number;
    pulse: number;
  }>;
};

export type EventTimelineApiResponse = {
  as_of_date?: string | null;
  events: Array<{
    date: string;
    label: string;
    event_name: string;
    event_type: string;
    region?: string | null;
    severity: number;
    synopsis: string;
  }>;
};

export type MarketStatusApiResponse = {
  latest_market_refresh_run?: {
    trigger_source?: string | null;
    started_at?: string | null;
    finished_at?: string | null;
    status?: string | null;
    rows?: Record<string, number | null>;
    error_message?: string | null;
    metadata?: Record<string, unknown> | null;
  } | null;
  latest_company_snapshot_time?: string | null;
  latest_sector_snapshot_time?: string | null;
  latest_macro_snapshot_time?: string | null;
  company_snapshot_count: number;
  sector_snapshot_count: number;
  macro_snapshot_count: number;
};

export type ModelStatusApiResponse = {
  model_name?: string | null;
  generated_at?: string | null;
  target_column?: string | null;
  target_transform?: string | null;
  prediction_cap?: number | null;
  feature_count?: number | null;
  metrics: Record<string, Record<string, number>>;
  latest_training_run?: {
    trigger_source?: string | null;
    started_at?: string | null;
    finished_at?: string | null;
    status?: string | null;
    rows?: Record<string, number | null>;
    error_message?: string | null;
    metrics?: Record<string, Record<string, number>> | null;
    artifacts_dir?: string | null;
  } | null;
  latest_ingestion_run?: {
    trigger_source?: string | null;
    started_at?: string | null;
    finished_at?: string | null;
    status?: string | null;
    rows?: Record<string, number | null>;
    error_message?: string | null;
    metadata?: Record<string, unknown> | null;
  } | null;
  top_features: Array<{
    rank: number;
    feature: string;
    coefficient: number;
    importance: number;
  }>;
};
