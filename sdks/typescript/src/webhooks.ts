import { createHmac, timingSafeEqual } from "node:crypto";
import type { VerifySignatureOptions } from "./types.ts";

const HEX64_RE = /^[0-9a-f]{64}$/;

/**
 * Verify a Klamingo `X-Klamingo-Signature` header (`t=<unix>,v1=<hex>`) in constant time.
 *
 * Computes `HMAC-SHA256(secret, `${t}.` + rawBody)` and checks that `t` is within
 * `±toleranceSeconds` (default 300s) of `now`.
 */
export function verifyKlamingoSignature(
  rawBody: string | Uint8Array | Buffer,
  signatureHeader: string,
  secret: string,
  options: VerifySignatureOptions = {},
): boolean {
  const toleranceSeconds = options.toleranceSeconds ?? 300;
  if (!secret || !signatureHeader || toleranceSeconds < 0) {
    return false;
  }

  let timestamp: number | null = null;
  const signatures: string[] = [];

  for (const part of signatureHeader.split(",")) {
    const eqIdx = part.indexOf("=");
    if (eqIdx === -1) {
      continue;
    }
    const key = part.slice(0, eqIdx).trim();
    const val = part.slice(eqIdx + 1).trim();
    if (key === "t") {
      if (timestamp !== null || !/^-?\d+$/.test(val)) {
        return false;
      }
      const parsed = Number.parseInt(val, 10);
      if (!Number.isSafeInteger(parsed)) {
        return false;
      }
      timestamp = parsed;
    } else if (key === "v1") {
      signatures.push(val.toLowerCase());
    }
  }

  if (timestamp === null || signatures.length === 0) {
    return false;
  }

  const currentTs = options.now ?? Math.floor(Date.now() / 1000);
  if (Math.abs(currentTs - timestamp) > toleranceSeconds) {
    return false;
  }

  const bodyBuf =
    typeof rawBody === "string"
      ? Buffer.from(rawBody, "utf8")
      : Buffer.isBuffer(rawBody)
        ? rawBody
        : Buffer.from(rawBody);

  const prefixBuf = Buffer.from(`${timestamp}.`, "utf8");
  const expectedHex = createHmac("sha256", Buffer.from(secret, "utf8"))
    .update(prefixBuf)
    .update(bodyBuf)
    .digest("hex");
  const expectedBuf = Buffer.from(expectedHex, "utf8");

  let matched = false;
  for (const candidate of signatures) {
    if (!HEX64_RE.test(candidate)) {
      continue;
    }
    const candidateBuf = Buffer.from(candidate, "utf8");
    if (candidateBuf.length === expectedBuf.length && timingSafeEqual(expectedBuf, candidateBuf)) {
      matched = true;
    }
  }
  return matched;
}
