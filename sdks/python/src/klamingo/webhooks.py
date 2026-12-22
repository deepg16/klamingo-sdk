"""Constant-time HMAC-SHA256 webhook signature verification for Klamingo outbound webhooks."""

from __future__ import annotations

import hashlib
import hmac
import re
import time

_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")


def verify_klamingo_signature(
    raw_body: bytes | str,
    signature_header: str,
    secret: str,
    tolerance_seconds: int = 300,
    now: int | None = None,
) -> bool:
    """Verify an `X-Klamingo-Signature` header (`t=<unix>,v1=<hex>`) in constant time.

    Computes `HMAC-SHA256(secret, f"{t}." + raw_body)` and validates that the timestamp
    is within `±tolerance_seconds` of `now` (rejecting both replays and future clock drift).
    """
    if not secret or not signature_header or tolerance_seconds < 0:
        return False

    timestamp: int | None = None
    signatures: list[str] = []
    for part in signature_header.split(","):
        key, sep, value = part.strip().partition("=")
        if not sep:
            continue
        k = key.strip()
        v = value.strip()
        if k == "t":
            if timestamp is not None:
                return False
            try:
                timestamp = int(v)
            except ValueError:
                return False
        elif k == "v1":
            signatures.append(v.lower())

    if timestamp is None or not signatures:
        return False

    current_ts = int(time.time()) if now is None else int(now)
    if abs(current_ts - timestamp) > tolerance_seconds:
        return False

    body_bytes = raw_body.encode("utf-8") if isinstance(raw_body, str) else raw_body
    signed_bytes = f"{timestamp}.".encode() + body_bytes
    expected = hmac.new(secret.encode("utf-8"), signed_bytes, hashlib.sha256).hexdigest()

    matched = False
    for candidate in signatures:
        if not _HEX64_RE.match(candidate):
            continue
        if hmac.compare_digest(expected, candidate):
            matched = True
    return matched
