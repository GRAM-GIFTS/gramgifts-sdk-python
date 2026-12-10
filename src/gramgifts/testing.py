"""Local response builders and a request recorder for application tests."""

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True, slots=True)
class MockReply:
    body: dict[str, Any]
    status: int = 200
    headers: dict[str, str] | None = None


def mock_success(
    data: dict[str, Any], *, stale: bool = False, partial: bool = False, credits_charged: int = 1
) -> MockReply:
    """Return a successful response with deterministic freshness and credit metadata."""
    return MockReply(
        {
            "data": data,
            "meta": {
                "requestId": "test-request",
                "checkedAt": 0,
                "sourceTime": 0,
                "freshness": "stale" if stale else "fresh",
                "partial": partial,
            },
        },
        headers={"X-API-Credits-Charged": str(credits_charged)},
    )


def mock_problem(status: int, code: str, *, retry_after: int | None = None) -> MockReply:
    """Return a structured API error, including optional Retry-After."""
    headers = {"Retry-After": str(retry_after)} if retry_after is not None else None
    return MockReply(
        {
            "status": status,
            "code": code,
            "detail": "Mock GramGifts API error.",
            "requestId": "test-request",
        },
        status,
        headers,
    )


class MockTransport(httpx.MockTransport):
    """Serve one reply per request and record the request URLs."""

    def __init__(self, *replies: MockReply) -> None:
        self.requests: list[str] = []

        def respond(request: httpx.Request) -> httpx.Response:
            index = len(self.requests)
            self.requests.append(str(request.url))
            if index >= len(replies):
                raise AssertionError("No mock GramGifts response remains.")
            reply = replies[index]
            return httpx.Response(reply.status, json=reply.body, headers=reply.headers)

        super().__init__(respond)
