"""Balanced grocery basket curator.

Selects items from an Uber Eats grocery store menu to create a
nutritionally balanced basket for ~1 week of meals. No arbitrary choices —
the algorithm picks for you based on dietary guidelines.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field


# ── Nutritional targets (USDA MyPlate, single adult, 1 week) ──────


@dataclass
class NutritionTarget:
    """Weekly grocery targets per person, by food group."""

    grains: int = 6        # servings-worth of items (bread, rice, oats, pasta)
    proteins: int = 5      # (chicken, eggs, beans, fish, ground meat)
    vegetables: int = 6    # (mixed veg, greens, onions, tomatoes, peppers)
    fruits: int = 4        # (bananas, apples, berries, oranges)
    dairy: int = 3         # (milk, yogurt, cheese)
    pantry: int = 3        # (oil, salt, spices, condiments)
    hydration: int = 1     # (water, juice)


# ── Food-group keyword classifier ────────────────────────────────

_GROUP_KEYWORDS: dict[str, list[str]] = {
    "grains": [
        "bread", "rice", "oat", "oatmeal", "pasta", "noodle", "tortilla",
        "cereal", "flour", "wrap", "pita", "bagel", "roll", "grain",
        "quinoa", "couscous", "cracker",
    ],
    "proteins": [
        "chicken", "beef", "turkey", "fish", "salmon", "tuna", "shrimp",
        "egg", "bean", "lentil", "tofu", "pork", "sausage", "ground",
        "steak", "thigh", "breast", "drumstick", "tilapia", "lamb",
        "protein", "jerky", "deli",
    ],
    "vegetables": [
        "vegetable", "broccoli", "carrot", "spinach", "lettuce", "kale",
        "tomato", "onion", "pepper", "potato", "sweet potato", "corn",
        "cucumber", "celery", "zucchini", "squash", "mushroom", "garlic",
        "cabbage", "cauliflower", "green bean", "pea", "salad", "mixed veg",
        "avocado",
    ],
    "fruits": [
        "fruit", "banana", "apple", "orange", "berry", "blueberry",
        "strawberry", "grape", "mango", "pineapple", "watermelon", "lemon",
        "lime", "peach", "pear", "cherry", "melon", "cantaloupe", "kiwi",
    ],
    "dairy": [
        "milk", "yogurt", "cheese", "butter", "cream", "sour cream",
        "cottage", "mozzarella", "cheddar", "parmesan", "dairy",
    ],
    "pantry": [
        "oil", "olive oil", "salt", "pepper", "spice", "sauce", "ketchup",
        "mustard", "mayo", "vinegar", "sugar", "honey", "syrup", "jam",
        "peanut butter", "seasoning", "soy sauce", "hot sauce", "broth",
        "stock", "canned", "tomato sauce", "pasta sauce",
    ],
    "hydration": [
        "water", "juice", "tea", "coffee", "coconut water",
    ],
}


def classify_item(title: str) -> str | None:
    """Return which food group a menu item belongs to, or None."""
    lower = title.lower()
    for group, keywords in _GROUP_KEYWORDS.items():
        for kw in keywords:
            if kw in lower:
                return group
    return None


# ── Menu item representation ─────────────────────────────────────


@dataclass
class MenuItem:
    id: str
    title: str
    price_cents: int  # price in cents
    group: str | None = None

    @property
    def price_dollars(self) -> float:
        return self.price_cents / 100.0


# ── Basket curator ───────────────────────────────────────────────


@dataclass
class BasketItem:
    item: MenuItem
    quantity: int = 1

    @property
    def subtotal_cents(self) -> int:
        return self.item.price_cents * self.quantity


@dataclass
class Basket:
    items: list[BasketItem] = field(default_factory=list)

    @property
    def total_cents(self) -> int:
        return sum(bi.subtotal_cents for bi in self.items)

    @property
    def total_dollars(self) -> float:
        return self.total_cents / 100.0

    def summary(self) -> str:
        lines = ["", "═══ MANNA — Your Grocery Basket ═══", ""]
        by_group: dict[str, list[BasketItem]] = {}
        for bi in self.items:
            g = bi.item.group or "other"
            by_group.setdefault(g, []).append(bi)

        for group in ["proteins", "vegetables", "fruits", "grains", "dairy", "pantry", "hydration", "other"]:
            group_items = by_group.get(group, [])
            if not group_items:
                continue
            lines.append(f"  {group.upper()}")
            for bi in group_items:
                price = f"${bi.subtotal_cents / 100:.2f}"
                qty = f"x{bi.quantity}" if bi.quantity > 1 else "     "
                lines.append(f"    {qty}  {bi.item.title:<40s} {price:>8s}")
            lines.append("")

        lines.append(f"  {'TOTAL':.<48s} ${self.total_dollars:>7.2f}")
        lines.append("")
        return "\n".join(lines)


def parse_menu_items(menu_data: dict) -> list[MenuItem]:
    """Extract MenuItem objects from the Uber Eats v2 menu response."""
    items: list[MenuItem] = []

    # The v2 menu structure: menus[] -> categories[] -> entities[] (items)
    for menu in menu_data.get("menus", [menu_data]):
        for category in menu.get("categories", menu.get("menu_categories", [])):
            for entity in category.get("entities", category.get("items", [])):
                item_id = entity.get("id", entity.get("external_id", ""))
                title = entity.get("title", entity.get("name", ""))
                # Price may be nested in price_info or directly
                price_info = entity.get("price_info", entity.get("price", {}))
                if isinstance(price_info, dict):
                    price = price_info.get("price", price_info.get("amount", 0))
                else:
                    price = price_info

                # Uber prices are often in cents or in amount_e5 (hundredths of cents)
                if isinstance(price, (int, float)) and price > 10000:
                    # Likely amount_e5 format: 750000 = $7.50
                    price_cents = int(price / 100)
                else:
                    price_cents = int(price)

                group = classify_item(title)
                items.append(MenuItem(
                    id=item_id,
                    title=title,
                    price_cents=price_cents,
                    group=group,
                ))

    return items


def curate_basket(
    available_items: list[MenuItem],
    budget_cents: int,
    household_size: int = 1,
) -> Basket:
    """Pick a balanced grocery basket from available items.

    Strategy: fill each food group to its weekly target, prioritising
    variety and staying within budget. No decision fatigue for Kiarash.
    """
    target = NutritionTarget()
    # Scale targets by household size
    targets = {
        "grains": target.grains * household_size,
        "proteins": target.proteins * household_size,
        "vegetables": target.vegetables * household_size,
        "fruits": target.fruits * household_size,
        "dairy": target.dairy * household_size,
        "pantry": target.pantry * household_size,
        "hydration": target.hydration * household_size,
    }

    # Bucket available items by group
    by_group: dict[str, list[MenuItem]] = {}
    for item in available_items:
        if item.group and item.price_cents > 0:
            by_group.setdefault(item.group, []).append(item)

    basket = Basket()
    remaining = budget_cents

    # Fill each food group with variety
    for group in ["proteins", "vegetables", "fruits", "grains", "dairy", "pantry", "hydration"]:
        pool = by_group.get(group, [])
        if not pool:
            continue

        needed = targets.get(group, 0)
        # Shuffle for variety across runs ("God sets the daily food")
        shuffled = list(pool)
        random.shuffle(shuffled)

        picked = 0
        for item in shuffled:
            if picked >= needed:
                break
            if item.price_cents > remaining:
                continue
            basket.items.append(BasketItem(item=item, quantity=1))
            remaining -= item.price_cents
            picked += 1

    return basket
