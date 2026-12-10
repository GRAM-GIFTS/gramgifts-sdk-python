from __future__ import annotations

import json
import math
import os
import re
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Literal, TypeAlias, cast
from urllib.parse import quote, urlsplit

import httpx

from ._response import ApiError, ApiResponse, ResponseHeaders, ResponseMeta, TransportError

DEFAULT_BASE_URL = "https://gramgifts.org/v1"
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
QueryValue: TypeAlias = str | int | Sequence[str] | None

_TOKEN = re.compile(r"[A-Za-z0-9._~+/-]+=*")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_INTEGER = re.compile(r"[0-9]{1,16}")


def config(api_key: str | None, base_url: str | None, timeout: float) -> tuple[str, str, float]:
    key = api_key if api_key is not None else os.environ.get("GRAMGIFTS_API_KEY", "")
    if _TOKEN.fullmatch(key) is None:
        raise ValueError("A valid GramGifts API key is required.")
    url = (
        base_url if base_url is not None else os.environ.get("GRAMGIFTS_BASE_URL", DEFAULT_BASE_URL)
    )
    if _CONTROL.search(url) or any(c in url for c in " \\?#"):
        raise ValueError(
            "base_url must be an HTTPS API root without credentials, query, or fragment."
        )
    parts = urlsplit(url)
    local = parts.hostname in ("localhost", "127.0.0.1", "::1")
    if (
        not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or (parts.scheme != "https" and not (parts.scheme == "http" and local))
        or parts.port == 0
    ):
        raise ValueError(
            "base_url must be an HTTPS API root without credentials, query, or fragment."
        )
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be a positive number of seconds.")
    return key, url.rstrip("/"), timeout


def segment(value: str) -> str:
    if not value.strip() or value in {".", ".."} or _CONTROL.search(value):
        raise ValueError("API path parameters must be nonempty strings.")
    return quote(value, safe="")


def query_params(query: Mapping[str, QueryValue]) -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in query.items():
        if value is None:
            continue
        if isinstance(value, str) or type(value) is int:
            out[key] = str(value)
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            if not value:
                continue
            if all(isinstance(item, str) and item.strip() and "," not in item for item in value):
                out[key] = ",".join(value)
            else:
                raise ValueError(f"Invalid API query value for {key}.")
        else:
            raise ValueError(f"Invalid API query value for {key}.")
    return out


def _response_headers(headers: httpx.Headers) -> ResponseHeaders:
    def count(name: str) -> int | None:
        raw = headers.get(name, "")
        if _INTEGER.fullmatch(raw) is None:
            return None
        value = int(raw)
        return value if value <= 9_007_199_254_740_991 else None

    raw_retry = headers.get("Retry-After")
    retry_after = count("Retry-After")
    if retry_after is None and raw_retry and not raw_retry.isdecimal():
        try:
            when = parsedate_to_datetime(raw_retry)
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            retry_after = max(0, math.ceil((when - datetime.now(timezone.utc)).total_seconds()))
        except (ValueError, TypeError, OverflowError):
            pass
    return ResponseHeaders(
        request_id=headers.get("X-Request-Id") or None,
        rate_limit=count("X-RateLimit-Limit"),
        credits_remaining=count("X-API-Credits-Remaining"),
        credits_charged=count("X-API-Credits-Charged"),
        retry_after_seconds=retry_after,
    )


def append_chunk(body: bytearray, chunk: bytes) -> None:
    if len(body) + len(chunk) > MAX_RESPONSE_BYTES:
        raise TransportError("invalid_response", "The API response exceeds the 8 MiB limit.")
    body.extend(chunk)


def parse_response(response: httpx.Response, body: bytearray, api_key: str) -> ApiResponse[object]:
    headers = _response_headers(response.headers)
    try:
        raw: object = json.loads(body.decode("utf-8"))
    except (ValueError, RecursionError):
        raw = None
    document = cast(dict[str, object], raw) if isinstance(raw, dict) else {}
    if not response.is_success:
        code = document.get("code")
        detail = document.get("detail")
        request_id = headers.request_id or document.get("requestId")
        if isinstance(request_id, str) and request_id:
            headers = replace(headers, request_id=request_id.replace(api_key, "[redacted]"))
        raise ApiError(
            response.status_code,
            code.replace(api_key, "[redacted]") if isinstance(code, str) else "http_error",
            detail.replace(api_key, "[redacted]")
            if isinstance(detail, str)
            else f"GramGifts API returned HTTP {response.status_code}.",
            headers,
        )
    data = document.get("data")
    meta = document.get("meta")
    if not isinstance(data, dict) or not isinstance(meta, dict):
        raise TransportError("invalid_response", "The API returned an invalid response envelope.")
    return ApiResponse(data, _read_meta(cast(dict[str, object], meta)), headers)


def _read_meta(meta: dict[str, object]) -> ResponseMeta:
    def timestamp(key: str) -> int | None:
        value = meta.get(key)
        if key in meta and (value is None or (type(value) is int and value >= 0)):
            return value
        raise TransportError("invalid_response", "The API response has invalid timestamps.")

    request_id, freshness, partial = (meta.get(k) for k in ("requestId", "freshness", "partial"))
    if (
        not isinstance(request_id, str)
        or not request_id
        or freshness not in ("fresh", "stale")
        or not isinstance(partial, bool)
    ):
        raise TransportError("invalid_response", "The API response is missing valid metadata.")
    return ResponseMeta(
        request_id,
        timestamp("checkedAt"),
        timestamp("sourceTime"),
        cast(Literal["fresh", "stale"], freshness),
        partial,
    )
