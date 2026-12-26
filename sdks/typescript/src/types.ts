export type TimeMode = "source_known" | "platform_known";
export type AlignmentMode = "knowledge_date" | "observation_date";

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
  conservative_available_at?: string | null;
  vintage_stage?: "advance" | "second" | "third" | "annual_revision" | string | null;
  acquisition_method?: "live_capture" | "official_archive_backfill" | string | null;
  evidence_format?: string | null;
  parser_version?: string | null;
  revision_number: number;
  supersedes_id: string | null;
  raw_s3_uri: string;
  raw_sha256: string;
  evidence_url: string;
  batch_id?: string | null;
  publication_id?: number | null;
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
  alignmentMode?: AlignmentMode;
  calendarTimezone?: string;
  limit?: number;
  allowConservativeBounds?: boolean;
}

export interface NetLiquidityComponent {
  series_id: string;
  value_numeric: string;
  observation_end: string;
  published_at: string | null;
  available_at?: string;
  timestamp_precision?: string;
  timestamp_basis?: string;
  conservative_available_at?: string | null;
  age_days?: number | null;
  revision_number?: number;
  raw_sha256: string;
}

export interface NetLiquidityPoint {
  date: string;
  is_partial_day?: boolean;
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
  alignment_mode?: AlignmentMode;
  calendar_timezone?: string;
  allow_conservative_bounds?: boolean;
  unit: string;
  formula: string;
  methodology_note?: string;
  data_version?: number;
  snapshot_id?: number;
  count: number;
  latest: NetLiquidityLatest | null;
  series: NetLiquidityPoint[];
}

export interface GetRevisionsParams {
  observationEnd: string | Date;
  asOf?: string | Date;
  timeMode?: TimeMode;
  allowConservativeBounds?: boolean;
  snapshotId?: number;
  publicationId?: number;
  correctionVersion?: number;
  queryPolicyVersion?: string;
}

export interface RevisionsResponse {
  series_id: string;
  observation_end: string;
  as_of?: string | null;
  time_mode?: TimeMode | null;
  snapshot_id?: number | null;
  correction_version?: number | null;
  query_policy_version?: string | null;
  revision_count: number;
  initial_value: string | null;
  latest_value: string | null;
  net_revision_delta: string | null;
  revisions: Observation[];
}

export interface FomcParsed {
  policy_action: string | null;
  target_range_low_pct: number | null;
  target_range_high_pct: number | null;
  vote_for: number | null;
  vote_against: number | null;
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
  evidence_format?: string | null;
  parser_version?: string | null;
  batch_id?: string | null;
  publication_id?: number | null;
  // Deterministic SEC Form 8-K enrichments
  item_codes?: string[];
  item_labels?: Record<string, string>;
  materiality_tier?: "critical" | "standard" | "routine" | string;
  market_session?: "pre_market" | "regular_hours" | "after_hours" | string;
  is_amendment?: boolean;
  prior_8k_accession?: string | null;
  parent_match_status?: "matched" | "unresolved" | "not_applicable" | string;
  parent_match_confidence?: "high" | "medium" | "none" | string;
  // Deterministic Federal Reserve RSS enrichments
  release_category?: string;
  is_policy_decision?: boolean;
  fomc_parsed?: FomcParsed | null;
}

export type EventRecord = EventEntry;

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
  data_version?: number;
  snapshot_id?: number;
  count: number;
  events: EventEntry[];
}

export interface ProvenanceHashMetadata {
  hash_algorithm: "sha256" | string;
  hash_scope: "uncompressed_archive_bytes" | string;
  evidence_format: string;
  parser_version: string;
}

export interface ObservationProvenanceResponse extends ProvenanceHashMetadata {
  record_kind: "observation";
  record_id: string;
  series_id: string;
  observation_start: string;
  observation_end: string;
  value_numeric: string;
  unit: string;
  published_at: string | null;
  first_seen_at: string;
  available_at: string;
  superseded_at?: string | null;
  timestamp_precision?: string;
  coverage_class?: string;
  conservative_available_at?: string | null;
  vintage_stage?: string | null;
  acquisition_method?: string | null;
  revision_number: number;
  supersedes_id: string | null;
  raw_s3_uri: string;
  raw_sha256: string;
  evidence_url: string;
  source_id?: string | null;
  title?: string | null;
  attribution_text?: string | null;
  batch_id?: string | null;
  publication_id?: number | null;
}

export interface EventProvenanceResponse extends ProvenanceHashMetadata {
  record_kind: "event";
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
  batch_id?: string | null;
  publication_id?: number | null;
}

export type ProvenanceResponse = ObservationProvenanceResponse | EventProvenanceResponse;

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
