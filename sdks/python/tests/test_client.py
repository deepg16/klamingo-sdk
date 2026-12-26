"""Unit tests for KlamingoClient and AsyncKlamingoClient using httpx.MockTransport."""

from __future__ import annotations

import asyncio
import json
from datetime import UTC, date, datetime
from uuid import uuid4

import httpx
import pytest

from klamingo import AsyncKlamingoClient, KlamingoAPIError, KlamingoClient, __version__


def test_sync_client_all_endpoints_and_query_serialization() -> None:
    seen: list[tuple[str, str, dict[str, str], str | None, bytes]] = []
    record_id = str(uuid4())
    webhook_id = str(uuid4())

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(
            (
                request.method,
                request.url.path,
                dict(request.url.params),
                request.headers.get("authorization"),
                request.content,
            )
        )
        if request.url.path == "/v1/catalog":
            return httpx.Response(200, json={"count": 25, "datasets": []})
        if request.url.path == "/v1/observations":
            return httpx.Response(200, json={"series_id": "us.fed.h41.total_assets", "count": 1, "observations": []})
        if request.url.path == "/v1/derived/net-liquidity":
            return httpx.Response(
                200,
                json={"unit": "USD_MILLIONS", "count": 1, "latest": {"net_liquidity_usd_millions": 5950000.0}, "series": []},
            )
        if request.url.path == "/v1/revisions":
            return httpx.Response(200, json={"series_id": "us.bea.nipa.real_gdp_qoq_saar", "revision_count": 3})
        if request.url.path == "/v1/events":
            return httpx.Response(200, json={"count": 1, "events": []})
        if request.url.path == f"/v1/provenance/{record_id}":
            return httpx.Response(200, json={"record_id": record_id, "raw_sha256": "a" * 64})
        if request.url.path == "/v1/status/health":
            return httpx.Response(200, json={"status": "healthy", "uptime_30d_percent": 100.0})
        if request.method == "GET" and request.url.path == "/v1/webhooks":
            return httpx.Response(200, json={"count": 1, "webhooks": [{"webhook_id": webhook_id}]})
        if request.method == "POST" and request.url.path == "/v1/webhooks":
            return httpx.Response(201, json={"webhook_id": webhook_id, "signing_secret": "whsec_klm_abc"})
        if request.method == "DELETE" and request.url.path == f"/v1/webhooks/{webhook_id}":
            return httpx.Response(200, json={"deleted": True, "webhook_id": webhook_id})
        if request.method == "POST" and request.url.path == f"/v1/webhooks/{webhook_id}/test":
            return httpx.Response(202, json={"delivery_id": "del_1", "status": "queued"})
        if request.method == "GET" and request.url.path == f"/v1/webhooks/{webhook_id}/deliveries":
            return httpx.Response(200, json={"webhook_id": webhook_id, "count": 0, "deliveries": []})
        return httpx.Response(404, json={"detail": "Not found"})

    transport = httpx.MockTransport(handler)
    assert __version__ == "0.3.2"
    with KlamingoClient(api_key="klm_sbx_test123", transport=transport) as client:
        assert client.get_catalog()["count"] == 25
        obs = client.get_observations(
            "us.fed.h41.total_assets",
            as_of=datetime(2026, 11, 19, 21, 30, tzinfo=UTC),
            time_mode="source_known",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            limit=100,
            include_analytics=True,
        )
        assert obs["count"] == 1

        liq = client.get_net_liquidity(
            as_of=datetime(2026, 12, 18, 22, 0, tzinfo=UTC),
            time_mode="source_known",
            alignment_mode="observation_date",
            calendar_timezone="America/New_York",
            limit=5,
            allow_conservative_bounds=False,
        )
        assert liq["latest"]["net_liquidity_usd_millions"] == 5950000.0

        rev = client.get_revisions(
            "us.bea.nipa.real_gdp_qoq_saar",
            observation_end=date(2026, 9, 30),
        )
        assert rev["revision_count"] == 3

        ev = client.get_events(
            domain_id="macro.us.fed_policy",
            source_id="fed_board_rss",
            event_type="fed.fomc.statement",
            as_of="2026-12-01T00:00:00Z",
            time_mode="platform_known",
            limit=20,
        )
        assert ev["count"] == 1

        prov = client.get_provenance(record_id)
        assert prov["record_id"] == record_id

        health = client.get_health()
        assert health["status"] == "healthy"

        assert client.list_webhooks()["count"] == 1
        created = client.create_webhook(
            "https://hooks.example.com/klamingo",
            domains=["corporate.us.sec_filings"],
            event_types=["sec.8k.earnings_release"],
        )
        assert created["webhook_id"] == webhook_id
        assert client.test_webhook(webhook_id)["status"] == "queued"
        assert client.list_webhook_deliveries(webhook_id, limit=5)["count"] == 0
        assert client.delete_webhook(webhook_id)["deleted"] is True

    # Verify auth header and query/body serialization
    assert all(auth == "Bearer klm_sbx_test123" for _, _, _, auth, _ in seen)
    obs_params = seen[1][2]
    assert obs_params == {
        "series_id": "us.fed.h41.total_assets",
        "as_of": "2026-11-19T21:30:00+00:00",
        "time_mode": "source_known",
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
        "limit": "100",
        "include_analytics": "true",
    }
    liq_params = seen[2][2]
    assert liq_params == {
        "as_of": "2026-12-18T22:00:00+00:00",
        "time_mode": "source_known",
        "alignment_mode": "observation_date",
        "calendar_timezone": "America/New_York",
        "limit": "5",
        "allow_conservative_bounds": "false",
    }
    rev_params = seen[3][2]
    assert rev_params == {
        "series_id": "us.bea.nipa.real_gdp_qoq_saar",
        "observation_end": "2026-09-30",
    }
    ev_params = seen[4][2]
    assert ev_params["source_id"] == "fed_board_rss"
    assert ev_params["event_type"] == "fed.fomc.statement"
    assert ev_params["as_of"] == "2026-12-01T00:00:00Z"
    assert ev_params["time_mode"] == "platform_known"
    assert ev_params["limit"] == "20"

    create_body = json.loads(seen[8][4].decode("utf-8"))
    assert create_body == {
        "target_url": "https://hooks.example.com/klamingo",
        "domains": ["corporate.us.sec_filings"],
        "event_types": ["sec.8k.earnings_release"],
    }


def test_sync_client_raises_typed_api_error_with_rate_limit_header() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/observations":
            return httpx.Response(
                429,
                json={"detail": "Monthly quota exceeded."},
                headers={"X-RateLimit-Limit": "1000", "X-RateLimit-Remaining": "0"},
            )
        return httpx.Response(401, text="Unauthorized")

    transport = httpx.MockTransport(handler)
    with KlamingoClient(api_key="klm_sbx_limit", transport=transport) as client:
        with pytest.raises(KlamingoAPIError) as exc_info:
            client.get_observations("us.treasury.dts.tga_closing_balance")
        err = exc_info.value
        assert err.status_code == 429
        assert err.message == "Monthly quota exceeded."
        assert err.response_body == {"detail": "Monthly quota exceeded."}
        assert err.rate_limit_remaining == 0

        with pytest.raises(KlamingoAPIError) as exc_401:
            client.get_events()
        assert exc_401.value.status_code == 401
        assert exc_401.value.message == "Unauthorized"
        assert exc_401.value.rate_limit_remaining is None


def test_async_client_all_core_methods() -> None:
    webhook_id = str(uuid4())
    record_id = str(uuid4())

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/catalog":
            return httpx.Response(200, json={"count": 25, "datasets": []})
        if request.url.path == "/v1/observations":
            return httpx.Response(200, json={"count": 2, "observations": [{}, {}]})
        if request.url.path == "/v1/derived/net-liquidity":
            return httpx.Response(200, json={"count": 1, "latest": {"net_liquidity_usd_millions": 6000000.0}, "series": []})
        if request.url.path == "/v1/revisions":
            return httpx.Response(200, json={"net_revision_delta": "0.5"})
        if request.url.path == "/v1/events":
            return httpx.Response(200, json={"count": 3, "events": []})
        if request.url.path == f"/v1/provenance/{record_id}":
            return httpx.Response(200, json={"record_id": record_id})
        if request.url.path == "/v1/status/health":
            return httpx.Response(200, json={"status": "healthy"})
        if request.method == "POST" and request.url.path == "/v1/webhooks":
            return httpx.Response(201, json={"webhook_id": webhook_id})
        if request.method == "GET" and request.url.path == "/v1/webhooks":
            return httpx.Response(200, json={"count": 1, "webhooks": []})
        if request.method == "DELETE" and request.url.path == f"/v1/webhooks/{webhook_id}":
            return httpx.Response(200, json={"deleted": True})
        return httpx.Response(500, json={"detail": "Unexpected path"})

    async def _run() -> None:
        transport = httpx.MockTransport(handler)
        async with AsyncKlamingoClient(api_key="klm_pro_async", transport=transport) as client:
            assert (await client.get_catalog())["count"] == 25
            assert (await client.get_observations("us.fed.h41.total_assets", limit=2, include_analytics=False))["count"] == 2
            assert (
                await client.get_net_liquidity(
                    limit=1, alignment_mode="knowledge_date", allow_conservative_bounds=True
                )
            )["latest"]["net_liquidity_usd_millions"] == 6000000.0
            assert (
                await client.get_revisions("us.bea.nipa.real_gdp_qoq_saar", observation_end="2026-09-30")
            )["net_revision_delta"] == "0.5"
            assert (await client.get_events(limit=3))["count"] == 3
            assert (await client.get_provenance(record_id))["record_id"] == record_id
            assert (await client.get_health())["status"] == "healthy"
            assert (await client.create_webhook("https://hooks.example.com/a"))["webhook_id"] == webhook_id
            assert (await client.list_webhooks())["count"] == 1
            assert (await client.delete_webhook(webhook_id))["deleted"] is True

    asyncio.run(_run())


def test_get_revisions_requires_observation_end_and_rejects_limit() -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json={}))
    with KlamingoClient(api_key="klm_sbx_test", transport=transport) as client:
        with pytest.raises(TypeError):
            client.get_revisions("us.bea.nipa.real_gdp_qoq_saar")  # type: ignore[call-arg]
        with pytest.raises(TypeError):
            client.get_revisions(
                "us.bea.nipa.real_gdp_qoq_saar",
                observation_end="2026-06-30",
                limit=5,  # type: ignore[call-arg]
            )


def test_get_revisions_dual_time_and_replay_pin_serialization() -> None:
    captured: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/revisions"
        captured.append(dict(request.url.params))
        return httpx.Response(
            200,
            json={
                "series_id": "us.bls.cpi_u.all_items_sa",
                "observation_end": "2025-11-30",
                "revision_count": 2,
                "revisions": [],
            },
        )

    transport = httpx.MockTransport(handler)
    with KlamingoClient(api_key="klm_sbx_rev", transport=transport) as client:
        client.get_revisions(
            "us.bls.cpi_u.all_items_sa",
            observation_end="2025-11-30",
            time_mode="source_known",
            as_of="2026-03-01T00:00:00Z",
            allow_conservative_bounds=False,
            snapshot_id=650,
            correction_version=4,
            query_policy_version="2026-12-24.v1",
        )
        client.get_revisions(
            "us.bls.cpi_u.all_items_sa",
            observation_end=date(2025, 11, 30),
            time_mode="platform_known",
            as_of=datetime(2026, 3, 1, 0, 0, tzinfo=UTC),
            allow_conservative_bounds=True,
            publication_id=650,
        )

    assert captured[0] == {
        "series_id": "us.bls.cpi_u.all_items_sa",
        "observation_end": "2025-11-30",
        "as_of": "2026-03-01T00:00:00Z",
        "time_mode": "source_known",
        "allow_conservative_bounds": "false",
        "snapshot_id": "650",
        "correction_version": "4",
        "query_policy_version": "2026-12-24.v1",
    }
    assert captured[1] == {
        "series_id": "us.bls.cpi_u.all_items_sa",
        "observation_end": "2025-11-30",
        "as_of": "2026-03-01T00:00:00+00:00",
        "time_mode": "platform_known",
        "allow_conservative_bounds": "true",
        "publication_id": "650",
    }


def test_async_get_revisions_dual_time_serialization() -> None:
    captured: list[dict[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(dict(request.url.params))
        return httpx.Response(200, json={"series_id": "us.bls.cpi_u.all_items_sa", "revision_count": 2})

    async def _run() -> None:
        transport = httpx.MockTransport(handler)
        async with AsyncKlamingoClient(api_key="klm_sbx_rev_async", transport=transport) as client:
            res = await client.get_revisions(
                "us.bls.cpi_u.all_items_sa",
                observation_end="2025-11-30",
                time_mode="source_known",
                as_of="2026-03-01T00:00:00Z",
                allow_conservative_bounds=True,
                query_policy_version="2026-12-24.v1",
            )
            assert res["revision_count"] == 2

    asyncio.run(_run())
    assert captured == [
        {
            "series_id": "us.bls.cpi_u.all_items_sa",
            "observation_end": "2025-11-30",
            "as_of": "2026-03-01T00:00:00Z",
            "time_mode": "source_known",
            "allow_conservative_bounds": "true",
            "query_policy_version": "2026-12-24.v1",
        }
    ]
