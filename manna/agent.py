"""Manna agent — the brain that ties store discovery, menu reading,
basket curation, and ordering together.
"""

from __future__ import annotations

import json
import sys
import urllib.parse

from manna.config import Config
from manna.api.client import UberEatsClient
from manna.basket.curator import Basket, curate_basket, parse_menu_items


class MannaAgent:
    """Autonomous grocery ordering agent for Kiarash."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config.from_env()
        self.client = UberEatsClient(self.config)

    # ── Step 1: Discover grocery stores ──────────────────────

    def discover_stores(self) -> list[dict]:
        """Find grocery / convenience stores on the account."""
        stores = self.client.get_stores()

        grocery_keywords = [
            "grocery", "market", "mart", "supermarket", "food",
            "convenience", "bodega", "deli", "fresh",
        ]
        grocery_stores = []
        for store in stores:
            name = store.get("name", "").lower()
            merchant_type = (
                store.get("uber_merchant_type", {}).get("type", "").lower()
            )
            if any(kw in name or kw in merchant_type for kw in grocery_keywords):
                grocery_stores.append(store)

        # If none match keywords, return all — better than nothing
        return grocery_stores or stores

    # ── Step 2: Pick a store ─────────────────────────────────

    def pick_store(self, stores: list[dict]) -> dict | None:
        """Select the best grocery store.

        Prefers stores in preferred_store_ids, then ONLINE stores,
        then falls back to the first available.
        """
        if not stores:
            return None

        # Check preferred list first
        for sid in self.config.preferred_store_ids:
            for s in stores:
                if s.get("id") == sid:
                    return s

        # Prefer online stores
        for s in stores:
            orderability = s.get("orderability", {})
            if orderability.get("status") == "ONLINE":
                return s

        return stores[0]

    # ── Step 3: Read the menu and curate a basket ────────────

    def build_basket(self, store_id: str) -> Basket:
        """Fetch the store menu and curate a balanced grocery basket."""
        menu_data = self.client.get_menu(store_id)
        items = parse_menu_items(menu_data)

        if not items:
            print("⚠  No menu items found. The store may not have a menu uploaded yet.")
            print("   In sandbox mode, request test stores from Uber Integration Support.")
            return Basket()

        budget_cents = int(self.config.budget * 100)
        return curate_basket(
            items,
            budget_cents=budget_cents,
            household_size=self.config.household_size,
        )

    # ── Step 4: Generate an Uber Eats deep-link for checkout ─

    @staticmethod
    def generate_checkout_link(store_id: str, basket: Basket) -> str:
        """Build an Uber Eats deep-link URL.

        The Marketplace API is merchant-side (receives orders from
        customers) rather than a consumer ordering API. To actually
        place the order, we open the Uber Eats app/website with the
        store pre-selected.

        In the future, if Uber exposes a consumer checkout API or if
        Kiarash gets production approval for order-creation on behalf
        of his own account, this method will be upgraded to call the
        API directly.
        """
        # Uber Eats store deep link format
        base = f"https://www.ubereats.com/store/{store_id}"
        item_ids = [bi.item.id for bi in basket.items]
        if item_ids:
            qs = urllib.parse.urlencode({"items": ",".join(item_ids)})
            return f"{base}?{qs}"
        return base

    # ── Full pipeline ────────────────────────────────────────

    def run(self) -> Basket:
        """Execute the full manna pipeline: discover → pick → curate → present."""
        print("🍞 Manna — preparing your daily bread…\n")

        # 1. Discover
        print("  [1/4] Discovering grocery stores…")
        try:
            stores = self.discover_stores()
        except Exception as exc:
            print(f"\n⚠  Could not reach Uber Eats API: {exc}")
            print("   Running in demo mode with a sample basket.\n")
            return self._demo_basket()

        if not stores:
            print("  No stores found on your account.")
            print("  → Request test stores: http://t.uber.com/integration-support")
            return Basket()

        store_names = [s.get("name", "?") for s in stores[:5]]
        print(f"  Found {len(stores)} store(s): {', '.join(store_names)}")

        # 2. Pick
        print("  [2/4] Selecting best grocery store…")
        store = self.pick_store(stores)
        if not store:
            print("  No suitable store found.")
            return Basket()
        print(f"  → {store.get('name')} ({store.get('id', '?')[:8]}…)")

        # 3. Curate
        store_id = store["id"]
        print("  [3/4] Reading menu & curating balanced basket…")
        basket = self.build_basket(store_id)

        # 4. Present
        print("  [4/4] Basket ready.")
        print(basket.summary())

        link = self.generate_checkout_link(store_id, basket)
        print(f"  🔗 Complete your order: {link}\n")

        return basket

    # ── Demo mode (works without API credentials) ────────────

    def _demo_basket(self) -> Basket:
        """Generate a sample basket to show the agent works."""
        from manna.basket.curator import MenuItem, curate_basket

        sample_items = [
            ("Chicken Breast (2 lb)", "proteins", 799),
            ("Eggs (dozen)", "proteins", 349),
            ("Ground Turkey (1 lb)", "proteins", 499),
            ("Black Beans (can)", "proteins", 119),
            ("Salmon Fillet", "proteins", 799),
            ("Canned Tuna (4pk)", "proteins", 399),
            ("Broccoli Crowns", "vegetables", 199),
            ("Baby Spinach (bag)", "vegetables", 299),
            ("Yellow Onions (3 lb)", "vegetables", 249),
            ("Roma Tomatoes (6ct)", "vegetables", 199),
            ("Bell Peppers (3ct)", "vegetables", 299),
            ("Sweet Potatoes (3 lb)", "vegetables", 299),
            ("Carrots (2 lb bag)", "vegetables", 179),
            ("Bananas (bunch)", "fruits", 59),
            ("Apples Gala (3 lb)", "fruits", 349),
            ("Blueberries (pint)", "fruits", 299),
            ("Oranges (4ct)", "fruits", 299),
            ("White Rice (5 lb)", "grains", 399),
            ("Whole Wheat Bread", "grains", 279),
            ("Oatmeal (canister)", "grains", 349),
            ("Pasta Penne (1 lb)", "grains", 149),
            ("Flour Tortillas (10ct)", "grains", 249),
            ("Brown Rice (2 lb)", "grains", 299),
            ("Whole Milk (gallon)", "dairy", 379),
            ("Greek Yogurt (32oz)", "dairy", 449),
            ("Shredded Cheddar (8oz)", "dairy", 299),
            ("Olive Oil (16oz)", "pantry", 499),
            ("Salt & Pepper set", "pantry", 199),
            ("Tomato Sauce (jar)", "pantry", 179),
            ("Drinking Water (24pk)", "hydration", 349),
        ]

        items = [
            MenuItem(id=t.lower().replace(" ", "_"), title=t, price_cents=p, group=g)
            for t, g, p in sample_items
        ]

        budget_cents = int(self.config.budget * 100)
        basket = curate_basket(items, budget_cents, self.config.household_size)

        print(basket.summary())
        budget = self.config.budget
        print(f"  Budget: ${budget:.2f} | Basket: ${basket.total_dollars:.2f} | "
              f"Remaining: ${budget - basket.total_dollars:.2f}")
        print("\n  ℹ  This is a demo basket. Set UBER_CLIENT_ID and UBER_CLIENT_SECRET")
        print("     environment variables to connect to the live Uber Eats API.\n")
        return basket
