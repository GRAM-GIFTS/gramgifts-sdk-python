from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Literal, TypeVar

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class ResponseMeta:
    request_id: str
    checked_at: int | None
    source_time: int | None
    freshness: Literal["fresh", "stale"]
    partial: bool


@dataclass(frozen=True, slots=True)
class ResponseHeaders:
    request_id: str | None = None
    rate_limit: int | None = None
    credits_remaining: int | None = None
    credits_charged: int | None = None
    retry_after_seconds: int | None = None


@dataclass(frozen=True, slots=True)
class ApiResponse(Generic[T]):
    data: T
    meta: ResponseMeta
    headers: ResponseHeaders


class GramGiftsError(Exception):
    """Base class for API and transport failures."""


class ApiError(GramGiftsError):
    def __init__(self, status: int, code: str, message: str, headers: ResponseHeaders) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.headers = headers


class TransportError(GramGiftsError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
