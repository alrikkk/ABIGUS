"""FastAPI application entrypoint for ABIGUS."""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import router as abigus_router
from app.core.config import Settings, get_settings

logger = logging.getLogger("abigus")

EXPOSED_HEADERS = [
    "Content-Disposition",
    "X-Abigus-Carrier",
    "X-Abigus-Filename",
    "X-Abigus-Original-Filename",
    "X-Abigus-Original-Size",
    "X-Abigus-Carrier-Size",
    "X-Abigus-Format",
    "X-Abigus-Integrity",
]


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the ABIGUS FastAPI application."""
    resolved_settings = settings or get_settings()

    application = FastAPI(
        title="ABIGUS API",
        description="Store arbitrary files byte-for-byte inside unconventional carrier formats.",
        version="1.0.0",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=EXPOSED_HEADERS,
    )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error while processing request", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    application.include_router(abigus_router)
    return application


app = create_app()
