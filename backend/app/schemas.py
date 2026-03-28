from __future__ import annotations

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    database: str
    checked_at: datetime


class SectorOverviewItem(BaseModel):
    date: date
    sector: str
    sector_etf: str
    split: str
    actual_impact_score: float
    predicted_impact_score: float
    company_count: int
    market_snapshot_time: datetime | None = None
    market_date: date | None = None
    market_price: float | None = None
    market_previous_close: float | None = None
    market_change_amount: float | None = None
    market_change_percent: float | None = None
    market_volume: int | None = None


class SectorOverviewResponse(BaseModel):
    generated_at: datetime | None = None
    as_of_date: date
    market_snapshot_time: datetime | None = None
    sectors: list[SectorOverviewItem]


class CompanyDrilldownItem(BaseModel):
    ticker: str
    company: str
    sector: str
    sector_etf: str
    split: str
    target_value: float
    predicted_target: float
    actual_impact_score: float
    predicted_impact_score: float
    cluster: int | None = None
    corr_with_oil: float | None = None
    corr_with_sp500: float | None = None
    beta_to_sector: float | None = None
    beta_to_sp500: float | None = None
    company_volatility_30d: float | None = None
    excess_return_vs_sector_7d: float | None = None
    average_target: float | None = None
    market_snapshot_time: datetime | None = None
    market_date: date | None = None
    market_price: float | None = None
    market_previous_close: float | None = None
    market_change_amount: float | None = None
    market_change_percent: float | None = None
    market_volume: int | None = None


class SectorCompaniesResponse(BaseModel):
    generated_at: datetime | None = None
    as_of_date: date
    sector: str
    market_snapshot_time: datetime | None = None
    companies: list[CompanyDrilldownItem]


class HeatmapItem(BaseModel):
    id: str
    label: str
    item_type: str


class HeatmapResponse(BaseModel):
    as_of_date: date | None = None
    lookback_days: int
    items: list[HeatmapItem]
    matrix: list[list[float | None]]


class TrendPointResponse(BaseModel):
    date: date
    label: str
    impact: float
    benchmark: float
    pulse: float


class TrendSeriesResponse(BaseModel):
    as_of_date: date | None = None
    lookback_days: int
    mode: str
    source_id: str
    source_label: str
    benchmark_label: str
    points: list[TrendPointResponse] = Field(default_factory=list)


class NetworkNode(BaseModel):
    id: str
    label: str
    node_type: str
    sector: str | None = None
    cluster: int | None = None
    score: float | None = None
    size: float


class NetworkEdge(BaseModel):
    source: str
    target: str
    weight: float
    sign: str


class NetworkResponse(BaseModel):
    as_of_date: date | None = None
    lookback_days: int
    threshold: float
    nodes: list[NetworkNode]
    edges: list[NetworkEdge]


class FeatureImportanceItem(BaseModel):
    rank: int
    feature: str
    coefficient: float
    importance: float


class RunSummary(BaseModel):
    trigger_source: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    status: str | None = None
    rows: dict[str, int | None] = Field(default_factory=dict)
    error_message: str | None = None
    metrics: dict[str, dict[str, float]] | None = None
    artifacts_dir: str | None = None
    metadata: dict[str, Any] | None = None


class ModelStatusResponse(BaseModel):
    model_name: str | None = None
    generated_at: datetime | None = None
    target_column: str | None = None
    target_transform: str | None = None
    prediction_cap: float | None = None
    feature_count: int | None = None
    metrics: dict[str, dict[str, float]] = Field(default_factory=dict)
    latest_training_run: RunSummary | None = None
    latest_ingestion_run: RunSummary | None = None
    top_features: list[FeatureImportanceItem] = Field(default_factory=list)


class MarketStatusResponse(BaseModel):
    latest_market_refresh_run: RunSummary | None = None
    latest_company_snapshot_time: datetime | None = None
    latest_sector_snapshot_time: datetime | None = None
    latest_macro_snapshot_time: datetime | None = None
    company_snapshot_count: int = 0
    sector_snapshot_count: int = 0
    macro_snapshot_count: int = 0


class EventTimelineItem(BaseModel):
    date: date
    label: str
    event_name: str
    event_type: str
    region: str | None = None
    severity: float
    synopsis: str


class EventTimelineResponse(BaseModel):
    as_of_date: date | None = None
    events: list[EventTimelineItem] = Field(default_factory=list)
