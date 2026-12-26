"""Synchronous and asynchronous clients for the Klamingo REST API."""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any, Literal
from uuid import UUID

import httpx

from klamingo.exceptions import parse_api_error

if TYPE_CHECKING:
    from typing import Self

DEFAULT_BASE_URL = "https://api.klamingo.dev"
DEFAULT_TIMEOUT = 15.0
SDK_VERSION = "0.3.2"

TimeMode = Literal["source_known", "platform_known"]
AlignmentMode = Literal["knowledge_date", "observation_date"]


def _serialize_temporal(value: str | date | datetime | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def _compact_params(raw: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in raw.items() if v is not None}


def _build_headers(api_key: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/json",
        "User-Agent": f"klamingo-python/{SDK_VERSION}",
    }
    if api_key and api_key.strip():
        headers["Authorization"] = f"Bearer {api_key.strip()}"
    return headers


def _handle_response(response: httpx.Response) -> dict[str, Any]:
    if not 200 <= response.status_code < 300:
        raise parse_api_error(response)
    return response.json()


class KlamingoClient:
    """Synchronous Klamingo API client."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.BaseTransport | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=base_url.rstrip("/"),
            headers=_build_headers(api_key),
            timeout=timeout,
            transport=transport,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        resp = self._client.request(method, path, params=params, json=json_body)
        return _handle_response(resp)

    def get_catalog(self) -> dict[str, Any]:
        """List all live datasets, units, frequencies, coverage classes, and attribution."""
        return self._request("GET", "/v1/catalog")

    def get_observations(
        self,
        series_id: str,
        *,
        as_of: str | datetime | None = None,
        time_mode: TimeMode | None = None,
        start_date: str | date | None = None,
        end_date: str | date | None = None,
        limit: int | None = None,
        include_analytics: bool | None = None,
    ) -> dict[str, Any]:
        """Retrieve dual-time point-in-time observations for `series_id`."""
        params = _compact_params(
            {
                "series_id": series_id,
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "start_date": _serialize_temporal(start_date),
                "end_date": _serialize_temporal(end_date),
                "limit": limit,
                "include_analytics": (
                    "true" if include_analytics else "false"
                    if include_analytics is not None
                    else None
                ),
            }
        )
        return self._request("GET", "/v1/observations", params=params)

    def get_net_liquidity(
        self,
        *,
        as_of: str | datetime | None = None,
        time_mode: TimeMode = "source_known",
        alignment_mode: AlignmentMode = "knowledge_date",
        calendar_timezone: str | None = None,
        limit: int = 30,
        allow_conservative_bounds: bool = True,
    ) -> dict[str, Any]:
        """Compute point-in-time U.S. Net Liquidity (Fed H.4.1 Assets - TGA - ON RRP)."""
        params = _compact_params(
            {
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "alignment_mode": alignment_mode,
                "calendar_timezone": calendar_timezone,
                "limit": limit,
                "allow_conservative_bounds": "true" if allow_conservative_bounds else "false",
            }
        )
        return self._request("GET", "/v1/derived/net-liquidity", params=params)

    def get_revisions(
        self,
        series_id: str,
        observation_end: str | date,
        *,
        as_of: str | datetime | None = None,
        time_mode: TimeMode | None = None,
        allow_conservative_bounds: bool | None = None,
        snapshot_id: int | None = None,
        publication_id: int | None = None,
        correction_version: int | None = None,
        query_policy_version: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve append-only revision history and net delta for a period."""
        params = _compact_params(
            {
                "series_id": series_id,
                "observation_end": _serialize_temporal(observation_end),
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "allow_conservative_bounds": (
                    "true"
                    if allow_conservative_bounds
                    else "false"
                    if allow_conservative_bounds is not None
                    else None
                ),
                "snapshot_id": snapshot_id,
                "publication_id": publication_id,
                "correction_version": correction_version,
                "query_policy_version": query_policy_version,
            }
        )
        return self._request("GET", "/v1/revisions", params=params)

    def get_events(
        self,
        *,
        domain_id: str | None = None,
        source_id: str | None = None,
        event_type: str | None = None,
        ticker: str | None = None,
        cik: str | None = None,
        as_of: str | datetime | None = None,
        time_mode: TimeMode | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Query structured SEC 8-K and Federal Reserve policy events."""
        params = _compact_params(
            {
                "domain_id": domain_id,
                "source_id": source_id,
                "event_type": event_type,
                "ticker": ticker,
                "cik": cik,
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "limit": limit,
            }
        )
        return self._request("GET", "/v1/events", params=params)

    def get_provenance(self, record_id: str | UUID) -> dict[str, Any]:
        """Fetch cryptographic provenance and source evidence metadata for `record_id`."""
        return self._request("GET", f"/v1/provenance/{record_id}")

    def get_health(self) -> dict[str, Any]:
        """Fetch real-time public system health, source SLAs, and 30-day uptime."""
        return self._request("GET", "/v1/status/health")

    def list_webhooks(self) -> dict[str, Any]:
        """List active outbound webhook subscriptions for the authenticated API key."""
        return self._request("GET", "/v1/webhooks")

    def create_webhook(
        self,
        target_url: str,
        *,
        domains: list[str] | None = None,
        event_types: list[str] | None = None,
    ) -> dict[str, Any]:
        """Register an HTTPS outbound webhook subscription (returns `signing_secret` once)."""
        body = _compact_params(
            {
                "target_url": target_url,
                "domains": domains,
                "event_types": event_types,
            }
        )
        return self._request("POST", "/v1/webhooks", json_body=body)

    def delete_webhook(self, webhook_id: str | UUID) -> dict[str, Any]:
        """Delete an outbound webhook subscription."""
        return self._request("DELETE", f"/v1/webhooks/{webhook_id}")

    def test_webhook(self, webhook_id: str | UUID) -> dict[str, Any]:
        """Enqueue a signed `klamingo.webhook.test` delivery for `webhook_id`."""
        return self._request("POST", f"/v1/webhooks/{webhook_id}/test")

    def list_webhook_deliveries(
        self,
        webhook_id: str | UUID,
        *,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """List recent delivery attempts for `webhook_id`."""
        params = _compact_params({"limit": limit})
        return self._request("GET", f"/v1/webhooks/{webhook_id}/deliveries", params=params)


class AsyncKlamingoClient:
    """Asynchronous Klamingo API client."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        transport: httpx.AsyncBaseTransport | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers=_build_headers(api_key),
            timeout=timeout,
            transport=transport,
        )

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        resp = await self._client.request(method, path, params=params, json=json_body)
        return _handle_response(resp)

    async def get_catalog(self) -> dict[str, Any]:
        """List all live datasets, units, frequencies, coverage classes, and attribution."""
        return await self._request("GET", "/v1/catalog")

    async def get_observations(
        self,
        series_id: str,
        *,
        as_of: str | datetime | None = None,
        time_mode: TimeMode | None = None,
        start_date: str | date | None = None,
        end_date: str | date | None = None,
        limit: int | None = None,
        include_analytics: bool | None = None,
    ) -> dict[str, Any]:
        """Retrieve dual-time point-in-time observations for `series_id`."""
        params = _compact_params(
            {
                "series_id": series_id,
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "start_date": _serialize_temporal(start_date),
                "end_date": _serialize_temporal(end_date),
                "limit": limit,
                "include_analytics": (
                    "true" if include_analytics else "false"
                    if include_analytics is not None
                    else None
                ),
            }
        )
        return await self._request("GET", "/v1/observations", params=params)

    async def get_net_liquidity(
        self,
        *,
        as_of: str | datetime | None = None,
        time_mode: TimeMode = "source_known",
        alignment_mode: AlignmentMode = "knowledge_date",
        calendar_timezone: str | None = None,
        limit: int = 30,
        allow_conservative_bounds: bool = True,
    ) -> dict[str, Any]:
        """Compute point-in-time U.S. Net Liquidity (Fed H.4.1 Assets - TGA - ON RRP)."""
        params = _compact_params(
            {
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "alignment_mode": alignment_mode,
                "calendar_timezone": calendar_timezone,
                "limit": limit,
                "allow_conservative_bounds": "true" if allow_conservative_bounds else "false",
            }
        )
        return await self._request("GET", "/v1/derived/net-liquidity", params=params)

    async def get_revisions(
        self,
        series_id: str,
        observation_end: str | date,
        *,
        as_of: str | datetime | None = None,
        time_mode: TimeMode | None = None,
        allow_conservative_bounds: bool | None = None,
        snapshot_id: int | None = None,
        publication_id: int | None = None,
        correction_version: int | None = None,
        query_policy_version: str | None = None,
    ) -> dict[str, Any]:
        """Retrieve append-only revision history and net delta for a period."""
        params = _compact_params(
            {
                "series_id": series_id,
                "observation_end": _serialize_temporal(observation_end),
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "allow_conservative_bounds": (
                    "true"
                    if allow_conservative_bounds
                    else "false"
                    if allow_conservative_bounds is not None
                    else None
                ),
                "snapshot_id": snapshot_id,
                "publication_id": publication_id,
                "correction_version": correction_version,
                "query_policy_version": query_policy_version,
            }
        )
        return await self._request("GET", "/v1/revisions", params=params)

    async def get_events(
        self,
        *,
        domain_id: str | None = None,
        source_id: str | None = None,
        event_type: str | None = None,
        ticker: str | None = None,
        cik: str | None = None,
        as_of: str | datetime | None = None,
        time_mode: TimeMode | None = None,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """Query structured SEC 8-K and Federal Reserve policy events."""
        params = _compact_params(
            {
                "domain_id": domain_id,
                "source_id": source_id,
                "event_type": event_type,
                "ticker": ticker,
                "cik": cik,
                "as_of": _serialize_temporal(as_of),
                "time_mode": time_mode,
                "limit": limit,
            }
        )
        return await self._request("GET", "/v1/events", params=params)

    async def get_provenance(self, record_id: str | UUID) -> dict[str, Any]:
        """Fetch cryptographic provenance and source evidence metadata for `record_id`."""
        return await self._request("GET", f"/v1/provenance/{record_id}")

    async def get_health(self) -> dict[str, Any]:
        """Fetch real-time public system health, source SLAs, and 30-day uptime."""
        return await self._request("GET", "/v1/status/health")

    async def list_webhooks(self) -> dict[str, Any]:
        """List active outbound webhook subscriptions for the authenticated API key."""
        return await self._request("GET", "/v1/webhooks")

    async def create_webhook(
        self,
        target_url: str,
        *,
        domains: list[str] | None = None,
        event_types: list[str] | None = None,
    ) -> dict[str, Any]:
        """Register an HTTPS outbound webhook subscription (returns `signing_secret` once)."""
        body = _compact_params(
            {
                "target_url": target_url,
                "domains": domains,
                "event_types": event_types,
            }
        )
        return await self._request("POST", "/v1/webhooks", json_body=body)

    async def delete_webhook(self, webhook_id: str | UUID) -> dict[str, Any]:
        """Delete an outbound webhook subscription."""
        return await self._request("DELETE", f"/v1/webhooks/{webhook_id}")

    async def test_webhook(self, webhook_id: str | UUID) -> dict[str, Any]:
        """Enqueue a signed `klamingo.webhook.test` delivery for `webhook_id`."""
        return await self._request("POST", f"/v1/webhooks/{webhook_id}/test")

    async def list_webhook_deliveries(
        self,
        webhook_id: str | UUID,
        *,
        limit: int | None = None,
    ) -> dict[str, Any]:
        """List recent delivery attempts for `webhook_id`."""
        params = _compact_params({"limit": limit})
        return await self._request("GET", f"/v1/webhooks/{webhook_id}/deliveries", params=params)
