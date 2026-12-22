"""Klamingo Example 02: EIA 5-Year Seasonal Band + Twice-Weekly CFTC COT Energy Scanner.

Demonstrates Compute-Then-Slice analytics: queries with `limit=1` so responses stay tiny
while `analytics` still reflects full 5-year EIA seasonal bands and 3-year CFTC COT indexes.
"""

from __future__ import annotations

import argparse
import os
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://api.klamingo.dev"

ENERGY_SERIES: tuple[tuple[str, str, str], ...] = (
    ("WTI Commercial Crude (excl. SPR)", "us.eia.petroleum.crude_stocks_excl_spr", "eia"),
    ("Lower 48 Natural Gas Storage", "us.eia.natural_gas.working_gas_storage", "eia"),
    ("WTI Managed Money Net (COT)", "us.cftc.cot.wti_managed_money_net", "cot"),
    ("NatGas Managed Money Net (COT)", "us.cftc.cot.natgas_managed_money_net", "cot"),
)


def fetch_series_latest_with_analytics(
    client: httpx.Client,
    series_id: str,
    *,
    time_mode: str = "platform_known",
) -> dict[str, Any]:
    resp = client.get(
        "/v1/observations",
        params={"series_id": series_id, "time_mode": time_mode, "limit": 1},
    )
    resp.raise_for_status()
    return resp.json()


def format_scanner_report(results: list[tuple[str, str, dict[str, Any]]]) -> str:
    lines = ["Klamingo Energy & Positioning Scanner (limit=1, Compute-Then-Slice full-history analytics)"]
    for label, kind, payload in results:
        obs_list = payload.get("observations") or []
        analytics = payload.get("analytics") or {}
        if not obs_list:
            lines.append(f"  - {label}: no observations available")
            continue
        latest = obs_list[-1]
        n_used = analytics.get("observation_count_used", len(obs_list))
        sha = str(latest.get("raw_sha256") or "")[:12]
        lines.append(
            f"\n[{label}] {payload['series_id']} "
            f"(obs_end={latest['observation_end']}, history_used={n_used}, sha256={sha}...)"
        )
        lines.append(f"  Latest Value : {latest['value_numeric']} {latest['unit']}")
        if kind == "eia":
            lines.append(
                f"  WoW Change   : {analytics.get('wow_change')} | "
                f"5Y Avg: {analytics.get('seasonal_5y_avg')} | "
                f"Diff vs 5Y: {analytics.get('diff_vs_5y_avg')} ({analytics.get('pct_vs_5y_avg')}%)"
            )
        else:
            lines.append(
                f"  Prior Delta  : {analytics.get('change_vs_prior')} | "
                f"3Y COT Index: {analytics.get('cot_index_3y')} | "
                f"52W Z-Score: {analytics.get('zscore_52w')} | "
                f"Regime: {analytics.get('crowding_regime')}"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None, *, client: httpx.Client | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan EIA 5Y seasonal bands and CFTC COT crowding.")
    parser.add_argument(
        "--time-mode",
        choices=("platform_known", "source_known"),
        default="platform_known",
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
        results = [
            (label, kind, fetch_series_latest_with_analytics(client, sid, time_mode=args.time_mode))
            for label, sid, kind in ENERGY_SERIES
        ]
    finally:
        if owns_client:
            client.close()

    print(format_scanner_report(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
