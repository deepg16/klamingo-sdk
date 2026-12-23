---
name: klamingo-macro-intel
description: Query primary-source U.S. macro, Fed net liquidity, Treasury auctions, EIA energy storage, twice-weekly CFTC COT positioning, and SEC Form 8-K filings via Klamingo's hosted MCP server or REST API with dual-time (?as_of=) look-ahead protection and SHA-256 provenance.
---

# Klamingo Macro & SEC Filing Intelligence

Use this skill whenever the user asks for verifiable U.S. macroeconomic releases, central bank liquidity, Treasury auction demand, weekly energy storage, CFTC Managed Money positioning, or real-time SEC Form 8-K events.

## 1. Hosted MCP Connection

```json
{
  "mcpServers": {
    "klamingo": {
      "url": "https://api.klamingo.dev/mcp",
      "headers": {
        "Authorization": "Bearer ${KLAMINGO_API_KEY}"
      }
    }
  }
}
```

Get an instant Sandbox key (`klm_sbx_...`) at `https://api.klamingo.dev`. Discovery calls (`initialize`, `tools/list`, `ping`, `GET /v1/catalog`, `GET /v1/status/health`, `GET /v1/account/me`) are unmetered.

## 2. MCP Tool Routing (All 7 Tools)

| User Intent | MCP Tool | Key Parameters |
| --- | --- | --- |
| Discover available series & units | `list_datasets` | *(none)* |
| Point-in-time macro/auction/energy series + analytics | `get_macro_as_of` | `series_id`, `as_of`, `time_mode`, `limit` |
| Audit GDP / NFP / EIA revision history | `compare_revisions` | `series_id`, `observation_end` |
| U.S. Net Liquidity (Fed Assets - TGA - ON RRP) | `get_net_liquidity_as_of` | `as_of`, `time_mode`, `alignment_mode`, `allow_conservative_bounds`, `limit` |
| WTI or NatGas inventory + COT positioning | `get_commodities_snapshot` | `commodity` (`"wti"` or `"natgas"`) |
| Structured SEC Form 8-K corporate filings | `get_sec_8k_events` | `ticker`, `event_type`, `as_of`, `time_mode`, `limit` |
| Federal Reserve FOMC & policy RSS releases | `get_fed_policy_events` | `limit` |

## 3. Point-in-Time Query Patterns (`source_known` vs `platform_known`)

- **Backtesting / historical replay:** Use `time_mode="source_known"` with an explicit ISO-8601 UTC `as_of`. This enforces exact agency publication timestamps:
  - Fed H.4.1: Thursday `16:30 ET` (never leaks Wednesday balance-sheet levels early).
  - Treasury Auctions (2Y/10Y/30Y): Auction day `13:05 ET`.
  - EIA Petroleum / NatGas: Wed / Thu `10:30 ET` (with official 2025–2027 holiday overrides, e.g. `2026-12-18` NatGas -> `2026-12-23T17:00:00Z`).
  - CFTC Disaggregated COT: Twice-weekly `Wed / Fri 15:30 ET` (2-day lag for `>= 2026-12-14`, legacy `Tue -> Fri` 3-day lag prior).
- **Full 5-year baseline / current snapshot:** Use `time_mode="platform_known"`. Historical API backfills without verified release dates are honestly tagged `coverage_class="latest_revised_only"` with `published_at=null`. Always inspect `coverage_summary.notice` when `source_known` returns fewer rows than `platform_known_total`.
- **Small-`limit` efficiency:** `analytics` is always computed over full point-in-time trailing history (`<= as_of`, `<= end_date`) *before* slicing to `limit`, so `limit=1` returns full-history z-scores, percentiles, and seasonal bands without wasting tokens.

## 4. EIA 5-Year Seasonal Band & CFTC COT Interpretation

- **EIA (`us.eia.petroleum.crude_stocks_excl_spr`, `us.eia.natural_gas.working_gas_storage`):**
  - Read `analytics.wow_change` (week-over-week build/draw), `seasonal_5y_avg`, `seasonal_5y_min`, `seasonal_5y_max`, `diff_vs_5y_avg`, and `pct_vs_5y_avg`.
  - Baseline strictly excludes the current year (prior 5 calendar years, ISO week ±1, requiring `>= 3` prior-year matches). Negative `diff_vs_5y_avg` indicates tighter-than-seasonal inventories (bullish fundamentals); positive indicates surplus.
- **CFTC COT (`us.cftc.cot.wti_managed_money_net`, `us.cftc.cot.natgas_managed_money_net`):**
  - Read `analytics.cot_index_3y` (0–100 range over trailing 3Y, requires `>= 26` prints), `zscore_52w` (requires `>= 12`), and `crowding_regime`:
    - `extreme_long` (`>= 90`): crowded long / squeeze risk on bearish inventory surprise.
    - `extreme_short` (`<= 10`): crowded short / short-covering risk on bullish draw.
    - `neutral` (`10..90`): balanced positioning.

## 5. SEC Form 8-K Materiality Tier Routing

Every `sec_edgar_8k` event includes deterministic enrichments (without reproducing Exhibit 99.1 verbatim):
- **`materiality_tier`:**
  - `critical`: Items `1.01`, `1.02`, `1.03`, `2.01`, `2.02` (earnings), `2.06`, `4.01`, `4.02` (restatement), `5.02` (executive departure/appointment). Escalate immediately.
  - `standard`: Items `2.03`, `2.04`, `2.05`, `3.01`, `3.02`, `5.03`, `5.07`. Log and summarize.
  - `routine`: Items `7.01`, `8.01`, `9.01` only. Deprioritize unless ticker-filtered.
- **`market_session`:** `pre_market` (`04:00–09:30 ET`), `regular_hours` (`09:30–16:00 ET`), or `after_hours` (`16:00–04:00 ET`).
- **`is_amendment`:** `true` for `8-K/A` filings (linked via `supersedes_id` when parent exists).

## 6. Citation Checklist

Every answer using Klamingo data must cite:
1. Exact `series_id` (or `source_id`) and `unit`.
2. `observation_end` and `published_at` (or note `latest_revised_only`).
3. `raw_sha256` (first 12+ hex chars) and canonical `evidence_url` / `source_url`.
