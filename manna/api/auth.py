"""OAuth 2.0 authentication for the Uber Eats Marketplace API."""

import time
import httpx

from manna.config import Config


class Auth:
    """Handles token acquisition and caching for Uber Eats API."""

    def __init__(self, config: Config) -> None:
        self._config = config
        self._token: str | None = None
        self._expires_at: float = 0.0

    @property
    def token(self) -> str:
        if self._token and time.time() < self._expires_at:
            return self._token
        self._refresh()
        assert self._token is not None
        return self._token

    def _refresh(self) -> None:
        resp = httpx.post(
            self._config.auth_url,
            data={
                "client_id": self._config.client_id,
                "client_secret": self._config.client_secret,
                "grant_type": "client_credentials",
                "scope": "eats.store eats.store.orders.read eats.order",
            },
        )
        resp.raise_for_status()
        body = resp.json()
        self._token = body["access_token"]
        # Refresh 5 minutes before expiry
        self._expires_at = time.time() + body.get("expires_in", 2592000) - 300

    def headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
