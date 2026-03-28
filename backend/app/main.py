from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes.analytics import router as analytics_router
from app.routes.events import router as events_router
from app.routes.health import router as health_router
from app.routes.market import router as market_router
from app.routes.model import router as model_router
from app.routes.sectors import router as sectors_router
from app.routes.trends import router as trends_router


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.api.app_name,
        version="0.1.0",
        description="Read API for the Event Impact Explorer dashboard.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.api.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/", tags=["meta"])
    def root() -> dict[str, object]:
        return {
            "name": settings.api.app_name,
            "status": "ok",
            "docs": "/docs",
        }

    app.include_router(health_router)
    app.include_router(sectors_router)
    app.include_router(analytics_router)
    app.include_router(trends_router)
    app.include_router(events_router)
    app.include_router(market_router)
    app.include_router(model_router)
    return app


app = create_app()
