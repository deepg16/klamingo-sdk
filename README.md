# Klamingo SDK, Examples, Agent Skill & Gemini CLI Extension

Official public developer repository for **[Klamingo Financial & Macro Intelligence](https://api.klamingo.dev)** — point-in-time U.S. macroeconomic data, Fed liquidity, Treasury auctions, EIA seasonal storage, twice-weekly CFTC COT, and SEC Form 8-K events with SHA-256 provenance.

- **Live No-Signup Data Console:** https://api.klamingo.dev
- **API Reference & Docs:** https://api.klamingo.dev/docs
- **Live System Status:** https://api.klamingo.dev/status
- **Hosted Streamable HTTP MCP Endpoint:** `https://api.klamingo.dev/mcp` (Official MCP Registry: `io.github.deepg16/klamingo@1.1.0`)

## What's Inside
- **25 normalized series across 10 federal sources** + 2 real-time event feeds (SEC Form 8-K, FOMC policy)
- **7 hosted MCP tools** (`list_datasets`, `get_macro_as_of`, `get_net_liquidity_as_of`, `get_commodities_snapshot`, `get_sec_8k_events`, `get_fed_policy_events`, `compare_revisions`)
- `sdks/python` — Official Python SDK (`pip install klamingo`, v0.3.0)
- `sdks/typescript` — Official TypeScript SDK (`npm install @klamingo/sdk`, v0.3.0)
- `examples/` — 3 runnable quant scripts (Net Liquidity regime, EIA/COT energy scanner, SEC 8-K materiality router)
- `skills/klamingo-macro-intel/SKILL.md` — Cross-agent skill for Claude Code, Codex, and Cursor
- `gemini-extension.json` & `GEMINI.md` — Native Gemini CLI extension

## Quick Start
1. Inspect live PostgreSQL previews without signing up at https://api.klamingo.dev
2. Generate a free Sandbox API key at https://api.klamingo.dev (9 instant requests/mo; 100 requests/mo after free email OTP verification; unmetered catalog/MCP discovery)
3. Run an example:
   ```bash
   export KLAMINGO_API_KEY="klm_..."
   python examples/01_net_liquidity_regime.py
   ```
