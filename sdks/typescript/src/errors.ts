export class KlamingoAPIError extends Error {
  readonly statusCode: number;
  readonly responseBody: unknown;
  readonly rateLimitRemaining: number | null;

  constructor(
    statusCode: number,
    message: string,
    responseBody: unknown = null,
    rateLimitRemaining: number | null = null,
  ) {
    super(`Klamingo API error ${statusCode}: ${message}`);
    this.name = "KlamingoAPIError";
    this.statusCode = statusCode;
    this.responseBody = responseBody;
    this.rateLimitRemaining = rateLimitRemaining;
  }
}

export async function parseApiError(response: Response): Promise<KlamingoAPIError> {
  const rawText = await response.text();
  let body: unknown = rawText;
  try {
    body = rawText ? JSON.parse(rawText) : null;
  } catch {
    body = rawText;
  }

  let message: string;
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail: unknown }).detail;
    message = typeof detail === "string" ? detail : JSON.stringify(detail);
  } else if (typeof body === "string" && body.trim().length > 0) {
    message = body.trim();
  } else {
    message = response.statusText || `HTTP ${response.status}`;
  }

  const rawRemaining = response.headers.get("X-RateLimit-Remaining");
  let rateLimitRemaining: number | null = null;
  if (rawRemaining !== null) {
    const parsed = Number.parseInt(rawRemaining.trim(), 10);
    if (!Number.isNaN(parsed)) {
      rateLimitRemaining = parsed;
    }
  }

  return new KlamingoAPIError(response.status, message, body, rateLimitRemaining);
}
