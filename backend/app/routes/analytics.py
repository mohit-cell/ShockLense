from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.schemas import HeatmapResponse, NetworkResponse
from app.services.dashboard import get_correlation_heatmap, get_network_graph


router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/correlations/heatmap", response_model=HeatmapResponse)
def correlation_heatmap(
    sector: str | None = Query(default=None),
    tickers: str | None = Query(default=None, description="Comma-separated list of ticker symbols."),
    lookback_days: int = Query(default=90, ge=30, le=365),
) -> HeatmapResponse:
    try:
        payload = get_correlation_heatmap(get_settings(), sector=sector, tickers=tickers, lookback_days=lookback_days)
        return HeatmapResponse(**payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/network", response_model=NetworkResponse)
def network_graph(
    sector: str | None = Query(default=None),
    tickers: str | None = Query(default=None, description="Comma-separated list of ticker symbols."),
    lookback_days: int = Query(default=90, ge=30, le=365),
    threshold: float = Query(default=0.35, ge=0.0, le=1.0),
) -> NetworkResponse:
    try:
        payload = get_network_graph(
            get_settings(),
            sector=sector,
            tickers=tickers,
            lookback_days=lookback_days,
            threshold=threshold,
        )
        return NetworkResponse(**payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
