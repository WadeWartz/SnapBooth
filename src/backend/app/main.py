import asyncio
from contextlib import asynccontextmanager

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router
from app.api.v1.layouts import router as studio_router
from app.api.v1.router import api_v1_router
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.exceptions import register_exception_handlers
from app.core.responses import success_response
from app.realtime.photo_socket import sio
from app.services.photo_outbox_service import run_outbox_worker


def create_app() -> FastAPI:
    """Create and configure the unified SnapBooth FastAPI application."""
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        worker = asyncio.create_task(
            run_outbox_worker(
                application.state.photo_outbox_session_factory,
                sio,
            ),
            name="photo-outbox-worker",
        )
        application.state.photo_outbox_task = worker
        try:
            yield
        finally:
            worker.cancel()
            try:
                await worker
            except asyncio.CancelledError:
                pass

    application = FastAPI(
        title=settings.PROJECT_NAME,
        version="0.3.0",
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        docs_url=f"{settings.API_V1_STR}/docs",
        redoc_url=f"{settings.API_V1_STR}/redoc",
        description="SnapBooth Backend API - Asynchronous FastAPI with PostgreSQL 16+ & SQLAlchemy 2.0",
        lifespan=lifespan,
    )
    application.state.photo_outbox_session_factory = AsyncSessionLocal

    # CORS Middleware Configuration
    origins = settings.CORS_ORIGINS if settings.CORS_ORIGINS else ["*"]
    application.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Page", "X-Page-Size", "X-Total-Count"],
    )

    # Register standard exception handlers
    register_exception_handlers(application)

    # Include API Routers
    application.include_router(api_v1_router)
    application.include_router(studio_router, prefix="/api", include_in_schema=False)
    application.include_router(
        health_router, prefix=f"{settings.API_V1_STR}/health", tags=["health"]
    )

    @application.get("/", summary="Root Endpoint")
    async def root():
        return {
            "message": f"Welcome to {settings.PROJECT_NAME}",
            "environment": settings.ENVIRONMENT,
            "docs": f"{settings.API_V1_STR}/docs",
            "health": f"{settings.API_V1_STR}/health/db",
        }

    @application.get("/health", tags=["Health"])
    async def health_check():
        return success_response(
            data={"status": "healthy"},
            message="SnapBooth API is running",
        )

    return application


fastapi_app = create_app()
asgi_app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)
app = fastapi_app
