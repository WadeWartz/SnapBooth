from fastapi import APIRouter

from app.api.v1 import admin, ai, assets, auth, events, layouts, photos, users

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(events.router)
api_v1_router.include_router(photos.router)
api_v1_router.include_router(layouts.router)
api_v1_router.include_router(assets.router, prefix="/assets", tags=["assets"])
api_v1_router.include_router(ai.router, prefix="/ai", tags=["ai-advisor"])
api_v1_router.include_router(admin.router)
