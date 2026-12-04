"""
Application entrypoint re-export for top-level uvicorn execution.
"""

from app.main import app, asgi_app, create_app, fastapi_app

__all__ = ["app", "asgi_app", "create_app", "fastapi_app"]
