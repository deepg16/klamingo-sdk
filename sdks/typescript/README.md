# Klamingo TypeScript SDK (`@klamingo/sdk`)

Zero-dependency TypeScript/JavaScript SDK for the [Klamingo API](https://api.klamingo.dev), built on native `fetch` and Node's `node:crypto`.

## Installation

```bash
npm install @klamingo/sdk
```

## Quickstart

```ts
import { KlamingoClient, KlamingoAPIError } from "@klamingo/sdk";

const client = new KlamingoClient({ apiKey: "klm_sbx_YOUR_KEY" });

const catalog = await client.getCatalog();
console.log(`Live series: ${catalog.count}`);

const obs = await client.getObservations("us.treasury.dts.tga_closing_balance", {
  timeMode: "platform_known",
  limit: 5,
});
console.log(obs.observations);
```

## Error Handling

Non-2xx responses throw `KlamingoAPIError` with `statusCode`, `message`, `responseBody`, and `rateLimitRemaining`:

```ts
try {
  await client.getObservations("us.fed.h41.total_assets");
} catch (err) {
  if (err instanceof KlamingoAPIError) {
    console.error(err.statusCode, err.message, err.rateLimitRemaining);
  }
}
```

## Verifying Outbound Webhook Signatures

```ts
import { verifyKlamingoSignature } from "@klamingo/sdk";

const isValid = verifyKlamingoSignature(
  rawBodyBuffer,
  req.headers["x-klamingo-signature"] ?? "",
  process.env.KLAMINGO_WEBHOOK_SECRET!,
  { toleranceSeconds: 300 },
);
```
