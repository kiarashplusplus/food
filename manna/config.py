import os
from dataclasses import dataclass, field


@dataclass
class Config:
    """All configuration for Manna, loaded from environment variables."""

    # Uber Eats API credentials
    client_id: str = ""
    client_secret: str = ""

    # Environment: "sandbox" or "production"
    environment: str = "sandbox"

    # Kiarash's delivery address in Houston, TX
    delivery_address: str = ""
    delivery_lat: float = 0.0
    delivery_lng: float = 0.0

    # Budget per grocery run (USD)
    budget: float = 80.0

    # Preferred grocery store IDs (set after first discovery)
    preferred_store_ids: list[str] = field(default_factory=list)

    # Household size (for portion scaling)
    household_size: int = 1

    @property
    def auth_url(self) -> str:
        if self.environment == "sandbox":
            return "https://sandbox-login.uber.com/oauth/v2/token"
        return "https://auth.uber.com/oauth/v2/token"

    @property
    def api_base(self) -> str:
        if self.environment == "sandbox":
            return "https://test-api.uber.com"
        return "https://api.uber.com"

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            client_id=os.environ.get("UBER_CLIENT_ID", ""),
            client_secret=os.environ.get("UBER_CLIENT_SECRET", ""),
            environment=os.environ.get("UBER_ENVIRONMENT", "sandbox"),
            delivery_address=os.environ.get(
                "DELIVERY_ADDRESS", "Houston, TX"
            ),
            delivery_lat=float(os.environ.get("DELIVERY_LAT", "29.7604")),
            delivery_lng=float(os.environ.get("DELIVERY_LNG", "-95.3698")),
            budget=float(os.environ.get("GROCERY_BUDGET", "80.0")),
            preferred_store_ids=_split_csv(
                os.environ.get("PREFERRED_STORE_IDS", "")
            ),
            household_size=int(os.environ.get("HOUSEHOLD_SIZE", "1")),
        )


def _split_csv(val: str) -> list[str]:
    return [s.strip() for s in val.split(",") if s.strip()]
