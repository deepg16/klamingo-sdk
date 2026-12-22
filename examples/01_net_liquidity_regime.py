"""Klamingo Example 01: U.S. Net Liquidity Regime & Component Provenance.

Calls GET /v1/derived/net-liquidity (Fed H.4.1 Total Assets - Treasury TGA - NY Fed ON RRP),
prints 1W/4W/13W liquidity impulses, classifies the regime, and displays SHA-256 proofs.
"""

from __future__ import annotations

import argparse
import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.klamingo.dev"


def classify_regime(delta_4w: float | None, delta_13w: float | None) -> str:
    """Classify macro liquidity impulse from 4W and 13W net liquidity deltas (USD millions)."""
    if delta_4w is None and delta_13w is None:
        return "insufficient_history"
    d4 = delta_4w or 0.0
    d13 = delta_13w or 0.0
    if d4 > 0 and d13 > 0:
        return "expanding (risk-on tailwind)"
    if d4 < 0 and d13 < 0:
        return "contracting (liquidity drain)"
    return "mixed / inflection"


def fetch_net_liquidity(
    client: httpx.Client,
    *,
    as_of: str | None = None,
    time_mode: str = "source_known",
    limit: int = 1,
) -> dict[str, Any]:
    params: dict[str, Any] = {"time_mode": time_mode, "limit": limit}
    if as_of:
        params["as_of"] = as_of
    resp = client.get("/v1/derived/net-liquidity", params=params)
    resp.raise_for_status()
    return resp.json()


def format_report(payload: dict[str, Any]) -> str:
    latest = payload.get("latest")
    if not latest:
        return "No net liquidity snapshot available for the requested as_of/time_mode."

    d1 = latest.get("delta_1w_usd_millions")
    d4 = latest.get("delta_4w_usd_millions")
    d13 = latest.get("delta_13w_usd_millions")
    regime = classify_regime(d4, d13)

    def _fmt_delta(val: float | None) -> str:
        return f"{val:+,.2f} M" if val is not None else "n/a"

    lines = [
        f"U.S. Net Liquidity Snapshot (date={latest['date']}, time_mode={payload['time_mode']})",
        f"  Net Liquidity : ${latest['net_liquidity_usd_millions']:,.2f} M ({payload['unit']})",
        f"  Reserves/Asset: {latest.get('reserves_to_assets_pct')}%",
        f"  1W Impulse    : {_fmt_delta(d1)}",
        f"  4W Impulse    : {_fmt_delta(d4)}",
        f"  13W Impulse   : {_fmt_delta(d13)}",
        f"  Regime        : {regime}",
        "  Component Provenance (raw_sha256):",
    ]
    components = latest.get("components") or {}
    for name in ("fed_total_assets", "tga_closing_balance", "on_rrp_balance", "reserve_balances"):
        comp = components.get(name)
        if not comp:
            continue
        lines.append(
            f"    - {comp['series_id']}: {comp['value_numeric']} "
            f"(obs_end={comp['observation_end']}, published_at={comp['published_at']}, "
            f"sha256={str(comp['raw_sha256'])[:12]}...)"
        )
    return "\n".join(lines)


def main(argv: list[str] | None = None, *, client: httpx.Client | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect U.S. Net Liquidity regime via Klamingo API.")
    parser.add_argument("--as-of", default=None, help="Optional ISO-8601 UTC timestamp")
    parser.add_argument(
        "--time-mode",
        choices=("source_known", "platform_known"),
        default="source_known",
    )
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
        payload = fetch_net_liquidity(client, as_of=args.as_of, time_mode=args.time_mode, limit=1)
    finally:
        if owns_client:
            client.close()

    print(format_report(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
