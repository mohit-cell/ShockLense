from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.config import get_settings
from app.schemas import SectorCompaniesResponse, SectorOverviewResponse
from app.services.dashboard import get_sector_companies, get_sector_overview


router = APIRouter(prefix="/api/sectors", tags=["sectors"])


@router.get("/overview", response_model=SectorOverviewResponse)
def sector_overview() -> SectorOverviewResponse:
    try:
        return SectorOverviewResponse(**get_sector_overview(get_settings()))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{sector}/companies", response_model=SectorCompaniesResponse)
def sector_companies(sector: str) -> SectorCompaniesResponse:
    try:
        return SectorCompaniesResponse(**get_sector_companies(get_settings(), sector))
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
