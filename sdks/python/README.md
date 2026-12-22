# Klamingo Python SDK (`klamingo`)

Thin, typed synchronous and asynchronous Python client for the [Klamingo API](https://api.klamingo.dev) with a single runtime dependency (`httpx`).

## Installation

```bash
pip install klamingo
# or with uv:
uv add klamingo
```

## Quickstart

```python
from klamingo import KlamingoClient, KlamingoAPIError

with KlamingoClient(api_key="klm_sbx_YOUR_KEY") as client:
    catalog = client.get_catalog()
    print(f"Live series: {catalog['count']}")

    obs = client.get_observations(
        "us.treasury.dts.tga_closing_balance",
        time_mode="platform_known",
        limit=5,
    )
    print(obs["observations"])
```

### Async Client

```python
import asyncio
from klamingo import AsyncKlamingoClient

async def main() -> None:
    async with AsyncKlamingoClient(api_key="klm_sbx_YOUR_KEY") as client:
        revisions = await client.get_revisions(
            "us.bea.nipa.real_gdp_qoq_saar",
            observation_end="2026-09-30",
        )
        print(revisions["net_revision_delta"])

asyncio.run(main())
```

## Error Handling

Non-2xx responses raise `KlamingoAPIError(status_code, message, response_body, rate_limit_remaining)`:

```python
from klamingo import KlamingoAPIError, KlamingoClient

try:
    with KlamingoClient(api_key="klm_sbx_YOUR_KEY") as client:
        client.get_observations("us.fed.h41.total_assets")
except KlamingoAPIError as exc:
    print(exc.status_code, exc.message, exc.rate_limit_remaining)
```

## Verifying Outbound Webhook Signatures

```python
from klamingo import verify_klamingo_signature

is_valid = verify_klamingo_signature(
    raw_body=request.body,
    signature_header=request.headers["X-Klamingo-Signature"],
    secret="whsec_klm_YOUR_WEBHOOK_SECRET",
    tolerance_seconds=300,
)
```
