from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.responses import success_response


def create_app() -> FastAPI:
    """Create and configure the SnapBooth FastAPI application."""
    application = FastAPI(
        title=settings.APP_NAME,
        version="0.3.0",
        description="SnapBooth Backend API Service",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)
    application.include_router(api_v1_router)

    @application.get("/health", tags=["Health"])
    async def health_check():
        return success_response(
            data={"status": "healthy"},
            message="SnapBooth API is running",
        )

    return application


app = create_app()
