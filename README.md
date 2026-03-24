# manna 🍞

God sets the daily food. This agent handles the delivery.

**Manna** is an autonomous grocery ordering agent that connects to the
[Uber Eats Marketplace API](https://developer.uber.com/docs/eats/introduction),
curates a nutritionally balanced basket of groceries, and gets it delivered
to Kiarash in Houston, TX — no decision fatigue, no endless scrolling.

## How it works

```
python -m manna
```

The agent runs a 4-step pipeline:

1. **Discover** — finds grocery stores provisioned to your Uber Eats developer account
2. **Pick** — selects the best available store (prefers your favorites, then online stores)
3. **Curate** — reads the store menu and builds a balanced basket covering proteins,
   vegetables, fruits, grains, dairy, pantry staples, and hydration
4. **Present** — prints the basket and a checkout link to complete the order

No API credentials? It runs in **demo mode** with a representative Houston grocery basket.

## Setup

```bash
# 1. Install
pip install -e .

# 2. Configure
cp .env.example .env
# Edit .env with your Uber Eats API credentials from
# https://developer.uber.com/dashboard

# 3. Run
python -m manna
```

### Environment variables

| Variable | Description | Default |
|---|---|---|
| `UBER_CLIENT_ID` | OAuth client ID from Uber developer dashboard | — |
| `UBER_CLIENT_SECRET` | OAuth client secret | — |
| `UBER_ENVIRONMENT` | `sandbox` or `production` | `sandbox` |
| `DELIVERY_ADDRESS` | Your delivery address | `Houston, TX` |
| `GROCERY_BUDGET` | Weekly budget in USD | `80.00` |
| `PREFERRED_STORE_IDS` | Comma-separated store IDs to prefer | — |
| `HOUSEHOLD_SIZE` | Number of people to feed | `1` |

## Architecture

```
manna/
├── config.py           # Environment-driven configuration
├── api/
│   ├── auth.py         # OAuth 2.0 client-credentials flow
│   └── client.py       # Uber Eats Marketplace API wrapper
├── basket/
│   └── curator.py      # Nutritional balancing & item selection
├── agent.py            # The orchestrating agent
└── __main__.py         # CLI entry point
```

### API endpoints used

| Endpoint | Purpose |
|---|---|
| `POST /oauth/v2/token` | Authenticate (sandbox or production) |
| `GET /v1/delivery/stores` | List stores on the account |
| `GET /v1/delivery/store/{id}` | Store details & status |
| `GET /v2/eats/stores/{id}/menus` | Full menu with items & prices |
| `GET /v1/delivery/order/{id}` | Order details (for tracking) |
| `POST /v1/delivery/order/{id}/accept` | Accept incoming orders |

### Sandbox vs Production

| | Sandbox | Production |
|---|---|---|
| Auth URL | `sandbox-login.uber.com` | `auth.uber.com` |
| API URL | `test-api.uber.com` | `api.uber.com` |
| Scopes | Auto-granted | Requires Uber approval |
| Stores | Test stores (request from support) | Live merchant stores |

## About the basket algorithm

The curator fills each USDA MyPlate food group to weekly targets:

- **Proteins** (5/week): chicken, eggs, fish, beans, ground meat
- **Vegetables** (6/week): broccoli, spinach, onions, tomatoes, peppers, potatoes
- **Fruits** (4/week): bananas, apples, berries, oranges
- **Grains** (6/week): rice, bread, oats, pasta, tortillas
- **Dairy** (3/week): milk, yogurt, cheese
- **Pantry** (3/week): oil, salt, sauce, peanut butter
- **Hydration** (1/week): water

Items are shuffled each run for variety — "God sets the daily food" means
you get what you get, and it's balanced.

## License

See [LICENSE](LICENSE).
