from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.config import get_settings
from app.schemas import TrendSeriesResponse
from app.services.dashboard import get_trend_series


router = APIRouter(prefix="/api/trends", tags=["trends"])


@router.get("/series", response_model=TrendSeriesResponse)
def trend_series(
    mode: str = Query(default="sector", pattern="^(sector|company|macro)$"),
    sector: str | None = Query(default=None),
    ticker: str | None = Query(default=None),
    macro_id: str | None = Query(default=None),
    lookback_days: int = Query(default=90, ge=7, le=365),
) -> TrendSeriesResponse:
    try:
        payload = get_trend_series(
            get_settings(),
            mode=mode,
            sector=sector,
            ticker=ticker,
            macro_id=macro_id,
            lookback_days=lookback_days,
        )
        return TrendSeriesResponse(**payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
