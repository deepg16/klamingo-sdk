"""Klamingo Example 03: SEC Form 8-K Materiality Tier & Market Session Router.

Queries GET /v1/events?source_id=sec_edgar_8k&time_mode=source_known and routes filings
by deterministic `materiality_tier` (`critical` / `standard` / `routine`) and `market_session`.
"""

from __future__ import annotations

import argparse
import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.klamingo.dev"


def fetch_sec_8k_events(
    client: httpx.Client,
    *,
    limit: int = 25,
    time_mode: str = "source_known",
    as_of: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {
        "source_id": "sec_edgar_8k",
        "time_mode": time_mode,
        "limit": limit,
    }
    if as_of:
        params["as_of"] = as_of
    resp = client.get("/v1/events", params=params)
    resp.raise_for_status()
    return resp.json()


def filter_and_format_events(
    payload: dict[str, Any],
    *,
    tier: str = "critical",
) -> str:
    events = payload.get("events") or []
    matched = [ev for ev in events if ev.get("materiality_tier") == tier]
    lines = [
        f"SEC Form 8-K Router (tier={tier!r}, matched={len(matched)}/{len(events)} filings)"
    ]
    if not matched:
        lines.append("  No filings matched the requested materiality tier.")
        return "\n".join(lines)

    for ev in matched:
        ticker = ev.get("ticker") or ev.get("cik") or "UNKNOWN"
        session = ev.get("market_session") or "unknown"
        codes = ", ".join(ev.get("item_codes") or [])
        amend = " [8-K/A]" if ev.get("is_amendment") else ""
        sha = str(ev.get("raw_sha256") or "")[:12]
        lines.append(
            f"  - [{session}] {ticker}{amend} | items=[{codes}] | "
            f"published_at={ev.get('published_at')} | sha256={sha}..."
        )
        if ev.get("source_url"):
            lines.append(f"      url: {ev['source_url']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None, *, client: httpx.Client | None = None) -> int:
    parser = argparse.ArgumentParser(description="Route SEC Form 8-K filings by materiality tier.")
    parser.add_argument(
        "--tier",
        choices=("critical", "standard", "routine"),
        default="critical",
    )
    parser.add_argument("--limit", type=int, default=25)
    parser.add_argument("--as-of", default=None)
    args = parser.parse_args(argv)

    owns_client = client is None
    if client is None:
        api_key = os.environ.get("KLAMINGO_API_KEY", "").strip()
        if not api_key:
            raise SystemExit("Set KLAMINGO_API_KEY (free key at https://api.klamingo.dev).")
        base_url = os.environ.get("KLAMINGO_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
        client = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
            timeout=15.0,
        )
    try:
        payload = fetch_sec_8k_events(client, limit=args.limit, as_of=args.as_of)
    finally:
        if owns_client:
            client.close()

    print(filter_and_format_events(payload, tier=args.tier))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
