from __future__ import annotations

import math
from dataclasses import dataclass

from ._response import ApiError


@dataclass(frozen=True, slots=True)
class RetryOptions:
    """Bound retries for rate limits and uncharged transient HTTP errors.

    max_retries counts additional attempts, excluding the first request.
    base_delay and max_delay are in seconds. Retry-After is honored up to max_delay.
    """

    max_retries: int = 2
    base_delay: float = 0.25
    max_delay: float = 5.0

    def __post_init__(self) -> None:
        if type(self.max_retries) is not int or not 0 <= self.max_retries <= 5:
            raise ValueError("max_retries must be an integer from 0 to 5.")
        if not all(
            math.isfinite(delay) and 0 <= delay <= 60 for delay in (self.base_delay, self.max_delay)
        ):
            raise ValueError("Retry delays must be numbers from 0 to 60 seconds.")


def retry_policy(retry: bool | RetryOptions) -> RetryOptions:
    if isinstance(retry, RetryOptions):
        return retry
    if isinstance(retry, bool):
        return RetryOptions(max_retries=2 if retry else 0)
    raise TypeError("retry must be a bool or RetryOptions.")


def retry_delay(error: ApiError, attempt: int, policy: RetryOptions) -> float | None:
    if (
        attempt >= policy.max_retries
        or error.code == "credits_exhausted"
        or (error.headers.credits_charged or 0) > 0
    ):
        return None

    retry_after = error.headers.retry_after_seconds
    throttled = error.status == 429 and retry_after is not None
    uncharged = error.status in (502, 503, 504) and error.headers.credits_charged == 0
    if not throttled and not uncharged:
        return None
    if retry_after is not None:
        return float(retry_after) if retry_after <= policy.max_delay else None
    return min(policy.max_delay, policy.base_delay * (1 << attempt))
