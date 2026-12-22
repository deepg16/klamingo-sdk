import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import test from "node:test";
import { verifyKlamingoSignature } from "../src/index.ts";

const SECRET = "whsec_klm_test_signing_secret_0123456789";
const BODY_STR = '{"event_type":"sec.8k.earnings_release","ticker":"AAPL"}';
const BODY_BUF = Buffer.from(BODY_STR, "utf8");
const NOW = 1_760_000_000;

function sign(body: Buffer, ts: number, secret = SECRET): string {
  const hex = createHmac("sha256", Buffer.from(secret, "utf8"))
    .update(Buffer.from(`${ts}.`, "utf8"))
    .update(body)
    .digest("hex");
  return `t=${ts},v1=${hex}`;
}

test("verifyKlamingoSignature accepts valid signatures for string and Buffer payloads", () => {
  const header = sign(BODY_BUF, NOW);
  assert.equal(verifyKlamingoSignature(BODY_STR, header, SECRET, { now: NOW }), true);
  assert.equal(verifyKlamingoSignature(BODY_BUF, header, SECRET, { now: NOW }), true);
  assert.equal(
    verifyKlamingoSignature(BODY_BUF, sign(BODY_BUF, NOW - 300), SECRET, { now: NOW }),
    true,
  );
  assert.equal(
    verifyKlamingoSignature(BODY_BUF, sign(BODY_BUF, NOW + 300), SECRET, { now: NOW }),
    true,
  );
});

test("verifyKlamingoSignature rejects expired timestamps and future clock drift", () => {
  assert.equal(
    verifyKlamingoSignature(BODY_BUF, sign(BODY_BUF, NOW - 301), SECRET, {
      toleranceSeconds: 300,
      now: NOW,
    }),
    false,
  );
  assert.equal(
    verifyKlamingoSignature(BODY_BUF, sign(BODY_BUF, NOW + 301), SECRET, {
      toleranceSeconds: 300,
      now: NOW,
    }),
    false,
  );
  assert.equal(
    verifyKlamingoSignature(BODY_BUF, sign(BODY_BUF, NOW), SECRET, {
      toleranceSeconds: -1,
      now: NOW,
    }),
    false,
  );
});

test("verifyKlamingoSignature rejects tampered payloads, wrong secrets, and malformed headers", () => {
  const header = sign(BODY_BUF, NOW);
  const tampered = Buffer.from('{"event_type":"sec.8k.earnings_release","ticker":"MSFT"}', "utf8");

  assert.equal(verifyKlamingoSignature(tampered, header, SECRET, { now: NOW }), false);
  assert.equal(verifyKlamingoSignature(BODY_BUF, header, "whsec_klm_wrong", { now: NOW }), false);
  assert.equal(verifyKlamingoSignature(BODY_BUF, header, "", { now: NOW }), false);

  const malformed = [
    "",
    "garbage",
    `t=${NOW}`,
    `v1=${"a".repeat(64)}`,
    `t=notanint,v1=${"a".repeat(64)}`,
    `t=${NOW},v1=shorthex`,
    `t=${NOW},v1=${"z".repeat(64)}`,
    `t=${NOW},t=${NOW},v1=${"a".repeat(64)}`,
  ];
  for (const bad of malformed) {
    assert.equal(verifyKlamingoSignature(BODY_BUF, bad, SECRET, { now: NOW }), false);
  }
});

test("verifyKlamingoSignature supports multiple v1 signatures during secret rotation", () => {
  const validHex = sign(BODY_BUF, NOW).split("v1=")[1];
  const rotated = `t=${NOW},v1=${"0".repeat(64)},v1=${validHex}`;
  assert.equal(verifyKlamingoSignature(BODY_BUF, rotated, SECRET, { now: NOW }), true);
});
