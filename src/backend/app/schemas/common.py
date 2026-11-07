from typing import Generic, Optional, TypeVar
from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standardized REST API response envelope mandated by Project Constitution."""

    success: bool = True
    data: Optional[T] = None
    message: str = "Operation completed successfully"
