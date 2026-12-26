import assert from "node:assert/strict";
import test from "node:test";
import { KlamingoAPIError, KlamingoClient, SDK_VERSION } from "../src/index.ts";

interface CapturedCall {
  url: URL;
  method: string;
  headers: Record<string, string>;
  body: string | null;
}

test("KlamingoClient wraps all REST and webhook endpoints with exact query serialization", async () => {
  const calls: CapturedCall[] = [];
  const recordId = "11111111-2222-3333-4444-555555555555";
  const eventRecordId = "66666666-7777-8888-9999-000000000000";
  const webhookId = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee";

  const mockFetch: typeof globalThis.fetch = async (input, init) => {
    const url = new URL(typeof input === "string" ? input : input.toString());
    const method = init?.method ?? "GET";
    const headers = (init?.headers ?? {}) as Record<string, string>;
    const body = typeof init?.body === "string" ? init.body : null;
    calls.push({ url, method, headers, body });

    const json = (data: unknown, status = 200) =>
      new Response(JSON.stringify(data), {
        status,
        headers: { "Content-Type": "application/json" },
      });

    if (url.pathname === "/v1/catalog") return json({ count: 25, datasets: [] });
    if (url.pathname === "/v1/observations") {
      return json({ series_id: "us.fed.h41.total_assets", count: 1, observations: [] });
    }
    if (url.pathname === "/v1/derived/net-liquidity") {
      return json({
        as_of: "2026-12-18T22:00:00Z",
        time_mode: "source_known",
        unit: "USD_MILLIONS",
        formula: "fed_total_assets - tga_closing_balance - on_rrp_balance",
        count: 1,
        latest: { net_liquidity_usd_millions: 5950000.0 },
        series: [],
      });
    }
    if (url.pathname === "/v1/revisions") {
      return json({ series_id: "us.bea.nipa.real_gdp_qoq_saar", revision_count: 3, net_revision_delta: "0.5" });
    }
    if (url.pathname === "/v1/events") {
      return json({
        count: 2,
        events: [
          {
            event_id: eventRecordId,
            domain_id: "corporate.us.sec_filings",
            event_type: "sec.8k.earnings_release",
            source_id: "sec_edgar_8k",
            source_event_id: "0000320193-26-000101",
            cik: "0000320193",
            ticker: "AAPL",
            published_at: "2026-12-18T21:00:00Z",
            first_seen_at: "2026-12-18T21:00:10Z",
            available_at: "2026-12-18T21:00:12Z",
            payload_json: {},
            raw_s3_uri: "s3://bucket/raw.json.gz",
            raw_sha256: "b".repeat(64),
            source_url: "https://www.sec.gov/Archives/edgar/data/320193/example",
            supersedes_id: null,
            materiality_tier: "critical",
            market_session: "after_hours",
            is_amendment: true,
            prior_8k_accession: "0000320193-26-000090",
            parent_match_status: "matched",
          },
        ],
      });
    }
    if (url.pathname === `/v1/provenance/${recordId}`) {
      return json({
        record_kind: "observation",
        record_id: recordId,
        series_id: "us.bea.nipa.real_gdp_qoq_saar",
        raw_sha256: "a".repeat(64),
        hash_algorithm: "sha256",
        hash_scope: "uncompressed_archive_bytes",
        evidence_format: "xlsx",
        parser_version: "bea_archive_xlsx_v1",
      });
    }
    if (url.pathname === `/v1/provenance/${eventRecordId}`) {
      return json({
        record_kind: "event",
        event_id: eventRecordId,
        domain_id: "corporate.us.sec_filings",
        source_id: "sec_edgar_8k",
        raw_sha256: "b".repeat(64),
        hash_algorithm: "sha256",
        hash_scope: "uncompressed_archive_bytes",
        evidence_format: "atom_xml",
        parser_version: "sec_edgar_8k_v1",
      });
    }
    if (url.pathname === "/v1/status/health") {
      return json({ status: "healthy", uptime_30d_percent: 100.0, sources: {}, canary: {} });
    }
    if (method === "GET" && url.pathname === "/v1/webhooks") {
      return json({ count: 1, webhooks: [{ webhook_id: webhookId }] });
    }
    if (method === "POST" && url.pathname === "/v1/webhooks") {
      return json({ webhook_id: webhookId, signing_secret: "whsec_klm_ts" }, 201);
    }
    if (method === "POST" && url.pathname === `/v1/webhooks/${webhookId}/test`) {
      return json({ delivery_id: "del_1", webhook_id: webhookId, status: "queued" }, 202);
    }
    if (method === "GET" && url.pathname === `/v1/webhooks/${webhookId}/deliveries`) {
      return json({ webhook_id: webhookId, count: 0, deliveries: [] });
    }
    if (method === "DELETE" && url.pathname === `/v1/webhooks/${webhookId}`) {
      return json({ deleted: true, webhook_id: webhookId });
    }
    return json({ detail: "Not found" }, 404);
  };

  assert.equal(SDK_VERSION, "0.3.2");
  const client = new KlamingoClient({ apiKey: "klm_sbx_ts_test", fetch: mockFetch });

  assert.equal((await client.getCatalog()).count, 25);
  assert.equal(
    (
      await client.getObservations("us.fed.h41.total_assets", {
        asOf: new Date("2026-11-19T21:30:00Z"),
        timeMode: "source_known",
        startDate: "2026-01-01",
        endDate: new Date("2026-12-31T00:00:00Z"),
        limit: 50,
        includeAnalytics: true,
      })
    ).count,
    1,
  );
  assert.equal(
    (
      await client.getNetLiquidity({
        asOf: new Date("2026-12-18T22:00:00Z"),
        timeMode: "source_known",
        alignmentMode: "observation_date",
        calendarTimezone: "America/New_York",
        limit: 5,
        allowConservativeBounds: false,
      })
    ).latest?.net_liquidity_usd_millions,
    5950000.0,
  );
  assert.equal(
    (
      await client.getRevisions("us.bea.nipa.real_gdp_qoq_saar", {
        observationEnd: "2026-09-30",
      })
    ).net_revision_delta,
    "0.5",
  );
  const evRes = await client.getEvents({
    domainId: "macro.us.fed_policy",
    sourceId: "fed_board_rss",
    eventType: "fed.fomc.statement",
    asOf: "2026-12-18T21:00:00Z",
    timeMode: "source_known",
    limit: 10,
  });
  assert.equal(evRes.count, 2);
  assert.equal(evRes.events[0]?.materiality_tier, "critical");
  assert.equal(evRes.events[0]?.parent_match_status, "matched");
  assert.equal(evRes.events[0]?.prior_8k_accession, "0000320193-26-000090");

  const obsProv = await client.getProvenance(recordId);
  assert.equal(obsProv.record_kind, "observation");
  if (obsProv.record_kind === "observation") {
    assert.equal(obsProv.record_id, recordId);
    assert.equal(obsProv.hash_scope, "uncompressed_archive_bytes");
    assert.equal(obsProv.evidence_format, "xlsx");
  }
  const evProv = await client.getProvenance(eventRecordId);
  assert.equal(evProv.record_kind, "event");
  if (evProv.record_kind === "event") {
    assert.equal(evProv.event_id, eventRecordId);
    assert.equal(evProv.hash_algorithm, "sha256");
  }
  assert.equal((await client.getHealth()).status, "healthy");
  assert.equal((await client.listWebhooks()).count, 1);
  assert.equal(
    (
      await client.createWebhook({
        targetUrl: "https://hooks.example.com/klamingo",
        domains: ["corporate.us.sec_filings"],
        eventTypes: ["sec.8k.earnings_release"],
      })
    ).webhook_id,
    webhookId,
  );
  assert.equal((await client.testWebhook(webhookId)).status, "queued");
  assert.equal((await client.listWebhookDeliveries(webhookId, 5)).count, 0);
  assert.equal((await client.deleteWebhook(webhookId)).deleted, true);

  for (const call of calls) {
    assert.equal(call.headers.Authorization, "Bearer klm_sbx_ts_test");
  }

  const obsSearch = calls[1].url.searchParams;
  assert.equal(obsSearch.get("series_id"), "us.fed.h41.total_assets");
  assert.equal(obsSearch.get("as_of"), "2026-11-19T21:30:00.000Z");
  assert.equal(obsSearch.get("time_mode"), "source_known");
  assert.equal(obsSearch.get("start_date"), "2026-01-01");
  assert.equal(obsSearch.get("end_date"), "2026-12-31");
  assert.equal(obsSearch.get("limit"), "50");
  assert.equal(obsSearch.get("include_analytics"), "true");

  const liqSearch = calls[2].url.searchParams;
  assert.equal(liqSearch.get("as_of"), "2026-12-18T22:00:00.000Z");
  assert.equal(liqSearch.get("time_mode"), "source_known");
  assert.equal(liqSearch.get("alignment_mode"), "observation_date");
  assert.equal(liqSearch.get("calendar_timezone"), "America/New_York");
  assert.equal(liqSearch.get("limit"), "5");
  assert.equal(liqSearch.get("allow_conservative_bounds"), "false");

  const revSearch = calls[3].url.searchParams;
  assert.equal(revSearch.get("series_id"), "us.bea.nipa.real_gdp_qoq_saar");
  assert.equal(revSearch.get("observation_end"), "2026-09-30");
  assert.equal(revSearch.get("time_mode"), null);
  assert.equal(revSearch.get("as_of"), null);
  assert.equal(revSearch.get("allow_conservative_bounds"), null);
  assert.equal(revSearch.get("limit"), null);

  const evSearch = calls[4].url.searchParams;
  assert.equal(evSearch.get("source_id"), "fed_board_rss");
  assert.equal(evSearch.get("as_of"), "2026-12-18T21:00:00Z");
  assert.equal(evSearch.get("time_mode"), "source_known");

  assert.deepEqual(JSON.parse(calls[9].body ?? "{}"), {
    target_url: "https://hooks.example.com/klamingo",
    domains: ["corporate.us.sec_filings"],
    event_types: ["sec.8k.earnings_release"],
  });
});

test("KlamingoClient throws KlamingoAPIError with statusCode, body, and rateLimitRemaining", async () => {
  const mockFetch: typeof globalThis.fetch = async (input) => {
    const url = new URL(typeof input === "string" ? input : input.toString());
    if (url.pathname === "/v1/observations") {
      return new Response(JSON.stringify({ detail: "Monthly quota exceeded." }), {
        status: 429,
        headers: {
          "Content-Type": "application/json",
          "X-RateLimit-Limit": "1000",
          "X-RateLimit-Remaining": "0",
        },
      });
    }
    return new Response("Unauthorized", { status: 401 });
  };

  const client = new KlamingoClient({ apiKey: "klm_sbx_quota", fetch: mockFetch });

  await assert.rejects(
    () => client.getObservations("us.treasury.dts.tga_closing_balance"),
    (err: unknown) => {
      assert.ok(err instanceof KlamingoAPIError);
      assert.equal(err.statusCode, 429);
      assert.match(err.message, /Monthly quota exceeded/);
      assert.deepEqual(err.responseBody, { detail: "Monthly quota exceeded." });
      assert.equal(err.rateLimitRemaining, 0);
      return true;
    },
  );

  await assert.rejects(
    () => client.getEvents(),
    (err: unknown) => {
      assert.ok(err instanceof KlamingoAPIError);
      assert.equal(err.statusCode, 401);
      assert.equal(err.rateLimitRemaining, null);
      return true;
    },
  );
});

test("KlamingoClient.getRevisions serializes timeMode, asOf, allowConservativeBounds, and replay pins", async () => {
  const urls: URL[] = [];
  const mockFetch: typeof globalThis.fetch = async (input) => {
    urls.push(new URL(typeof input === "string" ? input : input.toString()));
    return new Response(
      JSON.stringify({
        series_id: "us.bls.cpi_u.all_items_sa",
        observation_end: "2025-11-30",
        revision_count: 2,
        initial_value: "325.031",
        latest_value: "325.063",
        net_revision_delta: "0.032",
        revisions: [],
      }),
      { status: 200, headers: { "Content-Type": "application/json" } },
    );
  };

  const client = new KlamingoClient({ apiKey: "klm_sbx_rev_ts", fetch: mockFetch });
  const res1 = await client.getRevisions("us.bls.cpi_u.all_items_sa", {
    observationEnd: "2025-11-30",
    timeMode: "source_known",
    asOf: "2026-03-01T00:00:00Z",
    allowConservativeBounds: false,
    snapshotId: 650,
    correctionVersion: 4,
    queryPolicyVersion: "2026-12-24.v1",
  });
  assert.equal(res1.revision_count, 2);

  await client.getRevisions("us.bls.cpi_u.all_items_sa", {
    observationEnd: new Date("2025-11-30T00:00:00Z"),
    timeMode: "platform_known",
    asOf: new Date("2026-03-01T00:00:00Z"),
    allowConservativeBounds: true,
    publicationId: 650,
  });

  const q1 = urls[0].searchParams;
  assert.equal(q1.get("series_id"), "us.bls.cpi_u.all_items_sa");
  assert.equal(q1.get("observation_end"), "2025-11-30");
  assert.equal(q1.get("time_mode"), "source_known");
  assert.equal(q1.get("as_of"), "2026-03-01T00:00:00Z");
  assert.equal(q1.get("allow_conservative_bounds"), "false");
  assert.equal(q1.get("snapshot_id"), "650");
  assert.equal(q1.get("correction_version"), "4");
  assert.equal(q1.get("query_policy_version"), "2026-12-24.v1");

  const q2 = urls[1].searchParams;
  assert.equal(q2.get("observation_end"), "2025-11-30");
  assert.equal(q2.get("time_mode"), "platform_known");
  assert.equal(q2.get("as_of"), "2026-03-01T00:00:00.000Z");
  assert.equal(q2.get("allow_conservative_bounds"), "true");
  assert.equal(q2.get("publication_id"), "650");
});
