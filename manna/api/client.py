"""Uber Eats Marketplace API client.

Wraps the Store, Menu, and Order API suites documented at:
https://developer.uber.com/docs/eats/references/api/store_suite
https://developer.uber.com/docs/eats/references/api/v2/get-eats-stores-storeid-menu
https://developer.uber.com/docs/eats/references/api/order_suite
"""

from __future__ import annotations

import httpx

from manna.config import Config
from manna.api.auth import Auth


class UberEatsClient:
    """Thin wrapper around Uber Eats Marketplace API endpoints."""

    def __init__(self, config: Config) -> None:
        self._config = config
        self._auth = Auth(config)
        self._http = httpx.Client(
            base_url=config.api_base,
            timeout=30.0,
        )

    # ── Store API ──────────────────────────────────────────────

    def get_stores(self, page_size: int = 50) -> list[dict]:
        """List all stores provisioned to this developer account."""
        stores: list[dict] = []
        next_token: str | None = None

        while True:
            payload: dict = {"page_size": page_size}
            if next_token:
                payload["next_page_token"] = next_token

            resp = self._http.request(
                "GET",
                "/v1/delivery/stores",
                headers=self._auth.headers(),
                json=payload,
            )
            resp.raise_for_status()
            body = resp.json()
            stores.extend(body.get("stores", []))

            pagination = body.get("pagination_data", {})
            next_token = pagination.get("next_page_token")
            if not next_token:
                break

        return stores

    def get_store(self, store_id: str) -> dict:
        """Get details for a single store."""
        resp = self._http.get(
            f"/v1/delivery/store/{store_id}",
            headers=self._auth.headers(),
        )
        resp.raise_for_status()
        return resp.json()

    def get_store_status(self, store_id: str) -> dict:
        resp = self._http.get(
            f"/v1/delivery/store/{store_id}/status",
            headers=self._auth.headers(),
        )
        resp.raise_for_status()
        return resp.json()

    # ── Menu API (v2) ─────────────────────────────────────────

    def get_menu(self, store_id: str) -> dict:
        """Retrieve the full menu for a store."""
        resp = self._http.get(
            f"/v2/eats/stores/{store_id}/menus",
            headers=self._auth.headers(),
        )
        resp.raise_for_status()
        return resp.json()

    # ── Order API (Fulfillment v1) ────────────────────────────

    def get_order(self, order_id: str, expand: str = "carts,payment") -> dict:
        resp = self._http.get(
            f"/v1/delivery/order/{order_id}",
            headers=self._auth.headers(),
            params={"expand": expand},
        )
        resp.raise_for_status()
        return resp.json()

    def list_orders(
        self,
        store_id: str,
        state: str | None = None,
        page_size: int = 50,
    ) -> list[dict]:
        params: dict = {"page_size": page_size}
        if state:
            params["state"] = state

        resp = self._http.get(
            f"/v1/delivery/store/{store_id}/orders",
            headers=self._auth.headers(),
            params=params,
        )
        resp.raise_for_status()
        return resp.json().get("data", [])

    def accept_order(
        self,
        order_id: str,
        ready_for_pickup_time: str | None = None,
    ) -> None:
        payload: dict = {}
        if ready_for_pickup_time:
            payload["ready_for_pickup_time"] = ready_for_pickup_time

        resp = self._http.post(
            f"/v1/delivery/order/{order_id}/accept",
            headers=self._auth.headers(),
            json=payload,
        )
        resp.raise_for_status()

    def deny_order(self, order_id: str, reason: str = "OTHER") -> None:
        resp = self._http.post(
            f"/v1/delivery/order/{order_id}/deny",
            headers=self._auth.headers(),
            json={"deny_reason": {"reason": reason}},
        )
        resp.raise_for_status()

    def cancel_order(self, order_id: str, reason: str = "OTHER") -> None:
        resp = self._http.post(
            f"/v1/delivery/order/{order_id}/cancel",
            headers=self._auth.headers(),
            json={"reason": reason},
        )
        resp.raise_for_status()
