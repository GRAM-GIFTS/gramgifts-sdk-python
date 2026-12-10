from __future__ import annotations

import asyncio
import math
from collections.abc import Callable, Coroutine
from concurrent.futures import Future
from threading import Lock
from time import monotonic, sleep
from typing import Any, TypeVar

from ._response import ApiError, ResponseHeaders, TransportError

T = TypeVar("T")


class RateLimiter:
    """Pace requests across synchronous and asynchronous clients on one account."""

    def __init__(self, requests_per_second: float) -> None:
        if not math.isfinite(requests_per_second) or not 1 <= requests_per_second <= 1_000:
            raise ValueError("requests_per_second must be between 1 and 1000.")
        self._interval = 1 / requests_per_second
        self._next = 0.0
        self._lock = Lock()

    def _reserve(self) -> float:
        with self._lock:
            now = monotonic()
            slot = max(self._next, now)
            self._next = slot + self._interval
            return slot - now

    def wait(self) -> None:
        if delay := self._reserve():
            sleep(delay)

    async def wait_async(self) -> None:
        if delay := self._reserve():
            await asyncio.sleep(delay)


class PageBudget:
    def __init__(self, max_pages: int | None, max_credits: int | None) -> None:
        for value in (max_pages, max_credits):
            if value is not None and (type(value) is not int or not 0 <= value <= 999_999_999):
                raise ValueError(
                    "Pagination limits must be nonnegative integers of at most nine digits."
                )
        self.max_pages = max_pages
        self.remaining = max_credits
        self.pages = 0

    @property
    def has_next(self) -> bool:
        return (self.max_pages is None or self.pages < self.max_pages) and self.remaining != 0

    def accept(self, headers: ResponseHeaders) -> None:
        self.pages += 1
        if self.remaining is None:
            return
        charge = headers.credits_charged
        if charge is None or charge > self.remaining:
            raise TransportError(
                "invalid_response", "The API did not confirm the requested credit budget."
            )
        self.remaining -= charge

    def rejects(self, error: ApiError) -> bool:
        return (
            self.remaining is not None
            and error.status == 422
            and error.code == "credit_budget_exceeded"
        )


class Flights:
    """Coalesce requests from threads without holding a lock during I/O."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._pending: dict[object, Future[Any]] = {}

    def run(self, key: object, request: Callable[[], T]) -> T:
        with self._lock:
            pending = self._pending.get(key)
            if pending is None:
                leader: Future[T] = Future()
                self._pending[key] = leader
        if pending is not None:
            result: T = pending.result()
            return result
        try:
            result = request()
            leader.set_result(result)
            return result
        except BaseException as error:
            leader.set_exception(error)
            raise
        finally:
            with self._lock:
                del self._pending[key]


class AsyncFlights:
    """Share in-flight requests while keeping caller cancellation independent."""

    def __init__(self) -> None:
        self._pending: dict[object, asyncio.Task[Any]] = {}

    async def run(self, key: object, request: Callable[[], Coroutine[Any, Any, T]]) -> T:
        pending = self._pending.get(key)
        if pending is None:
            pending = asyncio.create_task(request())
            self._pending[key] = pending

            def clear(task: asyncio.Task[T]) -> None:
                self._pending.pop(key, None)
                if not task.cancelled():
                    task.exception()

            pending.add_done_callback(clear)
        result: T = await asyncio.shield(pending)
        return result
