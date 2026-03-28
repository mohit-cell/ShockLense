from __future__ import annotations

from fastapi import APIRouter, Query

from app.config import get_settings
from app.schemas import EventTimelineResponse
from app.services.dashboard import get_event_timeline


router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("/timeline", response_model=EventTimelineResponse)
def event_timeline(limit: int = Query(default=6, ge=1, le=12)) -> EventTimelineResponse:
    return EventTimelineResponse(**get_event_timeline(get_settings(), limit=limit))
