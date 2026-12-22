export type TimeMode = "source_known" | "platform_known";

export interface KlamingoClientOptions {
  apiKey?: string;
  baseUrl?: string;
  timeoutMs?: number;
  fetch?: typeof globalThis.fetch;
}

export interface DatasetCatalogEntry {
  series_id: string;
  domain_id: string;
  source_id: string;
  title: string;
  unit: string;
  frequency: string;
  seasonal_adjustment: string;
  coverage_class: string;
  attribution_text: string;
  last_captured_at: string | null;
}

export interface CatalogResponse {
  count: number;
  datasets: DatasetCatalogEntry[];
}

export interface Observation {
  record_id: string;
  series_id: string;
  observation_start: string;
  observation_end: string;
  value_numeric: string;
  unit: string;
  published_at: string | null;
  first_seen_at: string;
  available_at: string;
  superseded_at: string | null;
  timestamp_precision: string;
  coverage_class: string;
  revision_number: number;
  supersedes_id: string | null;
  raw_s3_uri: string;
  raw_sha256: string;
  evidence_url: string;
}

export interface GetObservationsParams {
  asOf?: string | Date;
  timeMode?: TimeMode;
  startDate?: string | Date;
  endDate?: string | Date;
  limit?: number;
  includeAnalytics?: boolean;
}

export interface CoverageSummary {
  returned_count: number;
  platform_known_total: number;
  source_known_total: number;
  notice: string | null;
}

export interface ObservationsResponse {
  series_id: string;
  as_of: string;
  time_mode: TimeMode;
  count: number;
  coverage_summary?: CoverageSummary;
  analytics?: Record<string, unknown> | null;
  observations: Observation[];
}

export interface GetNetLiquidityParams {
  asOf?: string | Date;
  timeMode?: TimeMode;
  limit?: number;
}

export interface NetLiquidityComponent {
  series_id: string;
  value_numeric: string;
  observation_end: string;
  published_at: string | null;
  raw_sha256: string;
}

export interface NetLiquidityPoint {
  date: string;
  net_liquidity_usd_millions: number;
  fed_total_assets: number;
  tga_closing_balance: number;
  on_rrp_balance: number;
  reserve_balances: number | null;
  reserves_to_assets_pct: number | null;
  components: Record<string, NetLiquidityComponent | null>;
}

export interface NetLiquidityLatest extends NetLiquidityPoint {
  delta_1w_usd_millions: number | null;
  delta_4w_usd_millions: number | null;
  delta_13w_usd_millions: number | null;
}

export interface NetLiquidityResponse {
  as_of: string;
  time_mode: TimeMode;
  unit: string;
  formula: string;
  count: number;
  latest: NetLiquidityLatest | null;
  series: NetLiquidityPoint[];
}

export interface GetRevisionsParams {
  observationEnd?: string | Date;
  limit?: number;
}

export interface RevisionsResponse {
  series_id: string;
  observation_end: string;
  revision_count: number;
  initial_value: string | null;
  latest_value: string | null;
  net_revision_delta: string | null;
  revisions: Observation[];
}

export interface EventEntry {
  event_id: string;
  domain_id: string;
  event_type: string;
  source_id: string;
  source_event_id: string;
  cik: string | null;
  ticker: string | null;
  published_at: string;
  first_seen_at: string;
  available_at: string;
  payload_json: Record<string, unknown>;
  raw_s3_uri: string;
  raw_sha256: string;
  source_url: string;
  supersedes_id: string | null;
}

export interface GetEventsParams {
  domainId?: string;
  sourceId?: string;
  eventType?: string;
  ticker?: string;
  cik?: string;
  asOf?: string | Date;
  timeMode?: TimeMode;
  limit?: number;
}

export interface EventsResponse {
  count: number;
  events: EventEntry[];
}

export interface ProvenanceResponse {
  record_id: string;
  series_id: string;
  observation_start: string;
  observation_end: string;
  value_numeric: string;
  unit: string;
  published_at: string | null;
  first_seen_at: string;
  available_at: string;
  revision_number: number;
  supersedes_id: string | null;
  raw_s3_uri: string;
  raw_sha256: string;
  evidence_url: string;
  attribution_text?: string;
}

export interface SourceHealth {
  status: "fresh" | "stale" | "unknown" | string;
  latest_success_at: string | null;
  latest_obs_date: string | null;
  age_seconds: number | null;
  sla_seconds: number;
  ingestion_warning: boolean;
}

export interface CanaryHealth {
  checked_at: string | null;
  latency_ms: number | null;
  mcp_tools_count: number | null;
}

export interface HealthResponse {
  status: "healthy" | "degraded" | "outage" | string;
  sources: Record<string, SourceHealth>;
  canary: CanaryHealth;
  ingest_quarantine_depth: number | null;
  webhook_dlq_depth: number | null;
  uptime_30d_percent: number | null;
}

export interface WebhookSubscription {
  webhook_id: string;
  target_url: string;
  domains: string[];
  event_types: string[] | null;
  is_active: boolean;
  created_at: string;
  signing_secret_suffix?: string;
}

export interface CreateWebhookParams {
  targetUrl: string;
  domains?: string[];
  eventTypes?: string[];
}

export interface CreateWebhookResponse {
  webhook_id: string;
  target_url: string;
  domains: string[];
  event_types: string[] | null;
  signing_secret: string;
  created_at: string;
  notice: string;
}

export interface WebhooksListResponse {
  count: number;
  webhooks: WebhookSubscription[];
}

export interface DeleteWebhookResponse {
  deleted: boolean;
  webhook_id: string;
}

export interface TestWebhookResponse {
  delivery_id: string;
  webhook_id: string;
  status: string;
}

export interface WebhookDelivery {
  delivery_id: string;
  webhook_id: string;
  event_type: string;
  status: string;
  http_status: number | null;
  attempts: number;
  last_attempt_at: string | null;
  last_error: string | null;
}

export interface WebhookDeliveriesResponse {
  webhook_id: string;
  count: number;
  deliveries: WebhookDelivery[];
}

export interface VerifySignatureOptions {
  toleranceSeconds?: number;
  now?: number;
}
