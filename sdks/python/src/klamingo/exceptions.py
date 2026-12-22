"""Typed exceptions for the Klamingo Python SDK."""

from __future__ import annotations

from typing import Any

import httpx


class KlamingoAPIError(Exception):
    """Raised when the Klamingo API returns a non-2xx HTTP response."""

    def __init__(
        self,
        status_code: int,
        message: str,
        response_body: Any = None,
        rate_limit_remaining: int | None = None,
    ) -> None:
        super().__init__(f"Klamingo API error {status_code}: {message}")
        self.status_code = status_code
        self.message = message
        self.response_body = response_body
        self.rate_limit_remaining = rate_limit_remaining


def parse_api_error(response: httpx.Response) -> KlamingoAPIError:
    """Build a `KlamingoAPIError` from a non-2xx `httpx.Response`."""
    body: Any
    try:
        body = response.json()
    except ValueError:
        body = response.text

    if isinstance(body, dict) and "detail" in body:
        detail = body["detail"]
        message = detail if isinstance(detail, str) else str(detail)
    elif isinstance(body, str) and body.strip():
        message = body.strip()
    else:
        message = response.reason_phrase or f"HTTP {response.status_code}"

    raw_remaining = response.headers.get("X-RateLimit-Remaining")
    rate_limit_remaining: int | None = None
    if raw_remaining is not None:
        try:
            rate_limit_remaining = int(raw_remaining.strip())
        except ValueError:
            rate_limit_remaining = None

    return KlamingoAPIError(
        status_code=response.status_code,
        message=message,
        response_body=body,
        rate_limit_remaining=rate_limit_remaining,
    )
