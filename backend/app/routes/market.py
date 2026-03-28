from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.schemas import MarketStatusResponse
from app.services.dashboard import get_market_status


router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/status", response_model=MarketStatusResponse)
def market_status() -> MarketStatusResponse:
    return MarketStatusResponse(**get_market_status(get_settings()))
