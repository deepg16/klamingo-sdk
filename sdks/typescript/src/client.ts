import { parseApiError } from "./errors.ts";
import type {
  CatalogResponse,
  CreateWebhookParams,
  CreateWebhookResponse,
  DeleteWebhookResponse,
  EventsResponse,
  GetEventsParams,
  GetNetLiquidityParams,
  GetObservationsParams,
  GetRevisionsParams,
  HealthResponse,
  KlamingoClientOptions,
  NetLiquidityResponse,
  ObservationsResponse,
  ProvenanceResponse,
  RevisionsResponse,
  TestWebhookResponse,
  WebhookDeliveriesResponse,
  WebhooksListResponse,
} from "./types.ts";

export const DEFAULT_BASE_URL = "https://api.klamingo.dev";
export const DEFAULT_TIMEOUT_MS = 15_000;
export const SDK_VERSION = "0.3.2";

function serializeDateOrTimestamp(value: string | Date | undefined, dateOnly = false): string | undefined {
  if (value === undefined) {
    return undefined;
  }
  if (value instanceof Date) {
    const iso = value.toISOString();
    return dateOnly ? iso.slice(0, 10) : iso;
  }
  return value;
}

export class KlamingoClient {
  private readonly apiKey: string | undefined;
  private readonly baseUrl: string;
  private readonly timeoutMs: number;
  private readonly fetchImpl: typeof globalThis.fetch;

  constructor(options: KlamingoClientOptions = {}) {
    this.apiKey = options.apiKey?.trim() || undefined;
    this.baseUrl = (options.baseUrl ?? DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
    this.fetchImpl = options.fetch ?? globalThis.fetch;
  }

  private async request<T>(
    method: string,
    path: string,
    query?: Record<string, string | number | boolean | undefined>,
    body?: Record<string, unknown>,
  ): Promise<T> {
    const url = new URL(`${this.baseUrl}${path}`);
    if (query) {
      for (const [key, value] of Object.entries(query)) {
        if (value !== undefined) {
          url.searchParams.set(key, String(value));
        }
      }
    }

    const headers: Record<string, string> = {
      Accept: "application/json",
      "User-Agent": `klamingo-ts/${SDK_VERSION}`,
    };
    if (this.apiKey) {
      headers.Authorization = `Bearer ${this.apiKey}`;
    }
    let serializedBody: string | undefined;
    if (body !== undefined) {
      headers["Content-Type"] = "application/json";
      serializedBody = JSON.stringify(body);
    }

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);
    try {
      const response = await this.fetchImpl(url.toString(), {
        method,
        headers,
        body: serializedBody,
        signal: controller.signal,
      });
      if (!response.ok) {
        throw await parseApiError(response);
      }
      return (await response.json()) as T;
    } finally {
      clearTimeout(timer);
    }
  }

  async getCatalog(): Promise<CatalogResponse> {
    return this.request<CatalogResponse>("GET", "/v1/catalog");
  }

  async getObservations(
    seriesId: string,
    params: GetObservationsParams = {},
  ): Promise<ObservationsResponse> {
    return this.request<ObservationsResponse>("GET", "/v1/observations", {
      series_id: seriesId,
      as_of: serializeDateOrTimestamp(params.asOf, false),
      time_mode: params.timeMode,
      start_date: serializeDateOrTimestamp(params.startDate, true),
      end_date: serializeDateOrTimestamp(params.endDate, true),
      limit: params.limit,
      include_analytics: params.includeAnalytics,
    });
  }

  async getNetLiquidity(params: GetNetLiquidityParams = {}): Promise<NetLiquidityResponse> {
    return this.request<NetLiquidityResponse>("GET", "/v1/derived/net-liquidity", {
      as_of: serializeDateOrTimestamp(params.asOf, false),
      time_mode: params.timeMode ?? "source_known",
      alignment_mode: params.alignmentMode ?? "knowledge_date",
      calendar_timezone: params.calendarTimezone,
      limit: params.limit ?? 30,
      allow_conservative_bounds: params.allowConservativeBounds ?? true,
    });
  }

  async getRevisions(
    seriesId: string,
    params: GetRevisionsParams,
  ): Promise<RevisionsResponse> {
    return this.request<RevisionsResponse>("GET", "/v1/revisions", {
      series_id: seriesId,
      observation_end: serializeDateOrTimestamp(params.observationEnd, true),
      as_of: serializeDateOrTimestamp(params.asOf, false),
      time_mode: params.timeMode,
      allow_conservative_bounds: params.allowConservativeBounds,
      snapshot_id: params.snapshotId,
      publication_id: params.publicationId,
      correction_version: params.correctionVersion,
      query_policy_version: params.queryPolicyVersion,
    });
  }

  async getEvents(params: GetEventsParams = {}): Promise<EventsResponse> {
    return this.request<EventsResponse>("GET", "/v1/events", {
      domain_id: params.domainId,
      source_id: params.sourceId,
      event_type: params.eventType,
      ticker: params.ticker,
      cik: params.cik,
      as_of: serializeDateOrTimestamp(params.asOf, false),
      time_mode: params.timeMode,
      limit: params.limit,
    });
  }

  async getProvenance(recordId: string): Promise<ProvenanceResponse> {
    return this.request<ProvenanceResponse>("GET", `/v1/provenance/${encodeURIComponent(recordId)}`);
  }

  async getHealth(): Promise<HealthResponse> {
    return this.request<HealthResponse>("GET", "/v1/status/health");
  }

  async listWebhooks(): Promise<WebhooksListResponse> {
    return this.request<WebhooksListResponse>("GET", "/v1/webhooks");
  }

  async createWebhook(params: CreateWebhookParams): Promise<CreateWebhookResponse> {
    const body: Record<string, unknown> = { target_url: params.targetUrl };
    if (params.domains !== undefined) {
      body.domains = params.domains;
    }
    if (params.eventTypes !== undefined) {
      body.event_types = params.eventTypes;
    }
    return this.request<CreateWebhookResponse>("POST", "/v1/webhooks", undefined, body);
  }

  async deleteWebhook(webhookId: string): Promise<DeleteWebhookResponse> {
    return this.request<DeleteWebhookResponse>(
      "DELETE",
      `/v1/webhooks/${encodeURIComponent(webhookId)}`,
    );
  }

  async testWebhook(webhookId: string): Promise<TestWebhookResponse> {
    return this.request<TestWebhookResponse>(
      "POST",
      `/v1/webhooks/${encodeURIComponent(webhookId)}/test`,
    );
  }

  async listWebhookDeliveries(
    webhookId: string,
    limit?: number,
  ): Promise<WebhookDeliveriesResponse> {
    return this.request<WebhookDeliveriesResponse>(
      "GET",
      `/v1/webhooks/${encodeURIComponent(webhookId)}/deliveries`,
      { limit },
    );
  }
}
