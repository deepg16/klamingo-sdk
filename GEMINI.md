# Klamingo Financial Intelligence MCP Context

You have access to the **Klamingo API** hosted Streamable HTTP MCP server (`https://api.klamingo.dev/mcp`), providing primary-source U.S. macro, central bank liquidity, energy, positioning, and SEC Form 8-K data with dual-time (`?as_of=`) look-ahead protection and cryptographic SHA-256 provenance.

## 7 Available MCP Tools

1. `list_datasets` — List all 25 live time series across 10 primary U.S. federal & SEC sources with canonical `series_id`, `unit`, `frequency`, `coverage_class`, and `attribution_text`. (Unmetered discovery.)
2. `get_macro_as_of(series_id, as_of, time_mode="source_known", start_date=None, end_date=None, limit=500)` — Retrieve point-in-time observations for any of the 25 series plus full-history deterministic `analytics` (computed *before* slicing to `limit`) and `coverage_summary`.
3. `compare_revisions(series_id, observation_end)` — Inspect append-only revision chains (e.g., BEA Real GDP Advance/Second/Third estimates, BLS NFP payroll revisions) and exact `net_revision_delta`.
4. `get_sec_8k_events(ticker=None, event_type=None, as_of=None, time_mode="source_known", limit=20)` — Retrieve structured SEC Form 8-K metadata events enriched with `item_codes`, `item_labels`, `materiality_tier` (`critical` / `standard` / `routine`), `market_session`, `is_amendment`, `prior_8k_accession`, and `parent_match_status`.
5. `get_fed_policy_events(limit=10)` — Retrieve Federal Reserve Board policy, FOMC statement, and H.4.1 balance-sheet RSS events enriched with `release_category`, `is_policy_decision`, and `fomc_parsed` (`policy_action`, `target_range_low_pct`, `target_range_high_pct`, `vote_for`, `vote_against`).
6. `get_commodities_snapshot(commodity="wti"|"natgas")` — Retrieve latest EIA weekly inventory (`THOUSAND_BARRELS` / `BCF`) paired with twice-weekly CFTC Managed Money net positioning (`CONTRACTS`), including full-history 5Y seasonal band and 3Y COT Index `analytics`.
7. `get_net_liquidity_as_of(as_of=None, time_mode="source_known", alignment_mode="knowledge_date", calendar_timezone="America/New_York", limit=30, allow_conservative_bounds=True)` — Compute point-in-time U.S. Net Liquidity (`Fed H.4.1 Total Assets - Treasury TGA - NY Fed ON RRP`) in `USD_MILLIONS` with `delta_1w_usd_millions`, `delta_4w_usd_millions`, `delta_13w_usd_millions`, `reserves_to_assets_pct`, and per-component `raw_sha256` proofs.

## Dual-Time Rules (`source_known` vs `platform_known`)

- **`time_mode="source_known"`** (default for backtesting and point-in-time analysis): Filters strictly on official agency publication timestamps (`published_at <= as_of`). Historical backfills without verified release timestamps carry `published_at: null` and `coverage_class: "latest_revised_only"` so look-ahead bias is never fabricated. Always check `coverage_summary.notice` if fewer rows return than expected.
- **`time_mode="platform_known"`** (default for full 5-year baseline charts and current-state dashboards): Filters on `available_at <= as_of`, returning complete 5-year history including `latest_revised_only` backfills.
- **Compute-Then-Slice Analytics:** Requesting `limit=1` still computes full trailing-history `analytics` (e.g., EIA 5-year seasonal band, CFTC 3-year COT Index, Treasury auction rolling-12 z-scores, CPI YoY/3M/6M annualized). Check `analytics.observation_count_used` before interpreting statistical metrics.

## Mandatory Citation & Provenance Etiquette

- Always cite the exact `series_id` (or `source_id`), `observation_end`, `published_at` (or note `latest_revised_only` when `null`), `unit`, and at least the first 12 hex chars of `raw_sha256` alongside the canonical `evidence_url` or `source_url`.
- Never fabricate intraday timestamps or extrapolate beyond `as_of`.
- Never claim Klamingo stores or reproduces verbatim SEC Exhibit 99.1 press release text — Klamingo serves structured 8-K metadata and canonical `sec.gov` links only.
