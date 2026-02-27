from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[Any] = Field(default_factory=list)


class Envelope(BaseModel):
    requestId: str
    traceId: str
    data: Any | None = None
    error: ErrorDetail | None = None
