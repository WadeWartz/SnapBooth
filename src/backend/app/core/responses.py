from typing import Any, Optional
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder


def success_response(
    data: Any = None,
    message: str = "Operation completed successfully",
    status_code: int = 200,
) -> JSONResponse:
    """Create a standardized JSON success response conforming to the constitution."""
    return JSONResponse(
        status_code=status_code,
        content={
            "success": True,
            "data": jsonable_encoder(data),
            "message": message,
        },
    )


def error_response(
    message: str,
    status_code: int = 400,
    data: Optional[Any] = None,
) -> JSONResponse:
    """Create a standardized JSON error response conforming to the constitution."""
    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "data": jsonable_encoder(data),
            "message": message,
        },
    )
