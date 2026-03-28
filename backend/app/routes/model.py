from __future__ import annotations

from fastapi import APIRouter, Query

from app.config import get_settings
from app.schemas import ModelStatusResponse
from app.services.dashboard import get_model_status


router = APIRouter(prefix="/api/model", tags=["model"])


@router.get("/status", response_model=ModelStatusResponse)
def model_status(top_n: int = Query(default=10, ge=1, le=25)) -> ModelStatusResponse:
    return ModelStatusResponse(**get_model_status(get_settings(), top_n=top_n))
