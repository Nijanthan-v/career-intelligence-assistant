"""FastAPI application entrypoint with lifespan init, request_id logging, and error handling."""

from contextlib import asynccontextmanager
import logging
import time
from typing import AsyncIterator
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.db.database import init_db
from app.exceptions import AppError
from app.logging_config import configure_logging, request_id_ctx
from app.routers import analysis, chat, documents, health

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Initialize logging and SQLite schema on startup."""
    settings = get_settings()
    configure_logging(settings.log_level)
    init_db(settings.sqlite_path)
    logger.info(
        "Backend application initialized",
        extra={"event": "app_startup", "sqlite_path": settings.sqlite_path, "chroma_path": settings.chroma_path},
    )
    yield


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title="Career Intelligence Assistant API",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex[:12]}"
        token = request_id_ctx.set(req_id)
        started = time.perf_counter()
        try:
            response = await call_next(request)
            latency_ms = round((time.perf_counter() - started) * 1000, 2)
            response.headers["X-Request-ID"] = req_id
            logger.info(
                "HTTP request completed",
                extra={
                    "event": "http_request",
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "latency_ms": latency_ms,
                },
            )
            return response
        finally:
            request_id_ctx.reset(token)

    @application.exception_handler(AppError)
    async def app_error_handler(_request: Request, exc: AppError) -> JSONResponse:
        logger.warning(
            exc.message,
            extra={"event": "app_error", "error_code": exc.error_code, "status_code": exc.status_code},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_code": exc.error_code},
        )

    @application.exception_handler(Exception)
    async def unhandled_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception", extra={"event": "unhandled_exception"})
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal server error occurred.", "error_code": "internal_error"},
        )

    application.include_router(health.router)
    application.include_router(documents.router)
    application.include_router(analysis.router)
    application.include_router(chat.router)
    return application


app = create_app()

