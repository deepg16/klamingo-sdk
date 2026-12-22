"""Unit tests for constant-time Klamingo outbound webhook signature verification."""

from __future__ import annotations

import hashlib
import hmac

from klamingo import verify_klamingo_signature

SECRET = "whsec_klm_test_signing_secret_0123456789"
BODY_BYTES = b'{"event_type":"sec.8k.earnings_release","ticker":"AAPL"}'
NOW = 1_760_000_000


def _sign(body: bytes, ts: int, secret: str = SECRET) -> str:
    digest = hmac.new(secret.encode("utf-8"), f"{ts}.".encode() + body, hashlib.sha256).hexdigest()
    return f"t={ts},v1={digest}"


def test_verify_valid_signature_bytes_and_str() -> None:
    sig = _sign(BODY_BYTES, NOW)
    assert verify_klamingo_signature(BODY_BYTES, sig, SECRET, tolerance_seconds=300, now=NOW) is True
    assert (
        verify_klamingo_signature(
            BODY_BYTES.decode("utf-8"), sig, SECRET, tolerance_seconds=300, now=NOW
        )
        is True
    )
    # Boundary at exact tolerance (300s old and 300s ahead)
    assert verify_klamingo_signature(BODY_BYTES, _sign(BODY_BYTES, NOW - 300), SECRET, now=NOW) is True
    assert verify_klamingo_signature(BODY_BYTES, _sign(BODY_BYTES, NOW + 300), SECRET, now=NOW) is True


def test_verify_rejects_expired_and_future_drift() -> None:
    expired = _sign(BODY_BYTES, NOW - 301)
    assert verify_klamingo_signature(BODY_BYTES, expired, SECRET, tolerance_seconds=300, now=NOW) is False

    future_drift = _sign(BODY_BYTES, NOW + 301)
    assert verify_klamingo_signature(BODY_BYTES, future_drift, SECRET, tolerance_seconds=300, now=NOW) is False

    assert verify_klamingo_signature(BODY_BYTES, _sign(BODY_BYTES, NOW), SECRET, tolerance_seconds=-1, now=NOW) is False


def test_verify_rejects_tampered_payload_wrong_secret_and_malformed_headers() -> None:
    sig = _sign(BODY_BYTES, NOW)

    # Tampered payload
    tampered = b'{"event_type":"sec.8k.earnings_release","ticker":"MSFT"}'
    assert verify_klamingo_signature(tampered, sig, SECRET, now=NOW) is False

    # Wrong or empty secret
    assert verify_klamingo_signature(BODY_BYTES, sig, "whsec_klm_wrong", now=NOW) is False
    assert verify_klamingo_signature(BODY_BYTES, sig, "", now=NOW) is False

    # Malformed headers
    for bad_header in (
        "",
        "garbage",
        f"t={NOW}",
        "v1=" + ("a" * 64),
        f"t=notanint,v1={'a' * 64}",
        f"t={NOW},v1=shorthex",
        f"t={NOW},v1={'z' * 64}",
        f"t={NOW},t={NOW},v1={'a' * 64}",
    ):
        assert verify_klamingo_signature(BODY_BYTES, bad_header, SECRET, now=NOW) is False


def test_verify_supports_multiple_v1_signatures_for_key_rotation() -> None:
    valid_sig = _sign(BODY_BYTES, NOW).split("v1=")[1]
    rotated_header = f"t={NOW},v1={'0' * 64},v1={valid_sig}"
    assert verify_klamingo_signature(BODY_BYTES, rotated_header, SECRET, now=NOW) is True
