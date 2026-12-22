# Klamingo Runnable Quant Examples

Three self-contained Python scripts demonstrating point-in-time macro liquidity, Compute-Then-Slice energy/COT analytics, and SEC Form 8-K materiality routing against [Klamingo API](https://api.klamingo.dev).

## 30-Second Setup

1. Grab a free instant Sandbox key (`klm_sbx_...`) at [https://api.klamingo.dev](https://api.klamingo.dev).
2. Install `httpx` (already included in this repo's `.venv`):
   ```bash
   pip install httpx
   ```
3. Export your key and run any script:
   ```bash
   export KLAMINGO_API_KEY="klm_sbx_YOUR_KEY"

   python examples/01_net_liquidity_regime.py
   python examples/02_eia_cot_energy_scanner.py
   python examples/03_sec_8k_materiality_router.py --tier critical
   ```

On Windows PowerShell:
```powershell
$env:KLAMINGO_API_KEY = "klm_sbx_YOUR_KEY"
python examples/01_net_liquidity_regime.py
```

## Included Scripts

| Script | Endpoint | What It Demonstrates |
| --- | --- | --- |
| `01_net_liquidity_regime.py` | `GET /v1/derived/net-liquidity` | Point-in-time `Fed Assets - TGA - ON RRP`, 1W/4W/13W impulses, regime classification, and component `raw_sha256` proofs |
| `02_eia_cot_energy_scanner.py` | `GET /v1/observations?limit=1` | Compute-Then-Slice full-history `analytics`: EIA 5Y seasonal band deviation + twice-weekly CFTC 3Y COT Index & crowding regime |
| `03_sec_8k_materiality_router.py` | `GET /v1/events?source_id=sec_edgar_8k` | Deterministic `materiality_tier` (`critical` / `standard` / `routine`) + `market_session` (`pre_market` / `regular_hours` / `after_hours`) routing |
