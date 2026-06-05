<div align="center">

# Orbperps 🔮

**A GPU-accelerated liquidation-cascade prediction engine for Solana perpetuals, with an agent on top.**

*See the liquidation map before the market does. Know where the cascade ignites.*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Node 18+](https://img.shields.io/badge/node-18+-green.svg)](https://nodejs.org/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com/)
[![CI](https://github.com/Orbperps/Orbperps/actions/workflows/ci.yml/badge.svg)](https://github.com/Orbperps/Orbperps/actions)
[![Solana](https://img.shields.io/badge/Solana-mainnet-9945FF.svg)](https://solana.com/)

[Quickstart](#quickstart) · [How it works](#how-it-works) · [The Orb](#the-orb) · [API](#api-reference)

</div>

---

## Why Orbperps exists

On Solana perps, the moves that hurt the most aren't driven by news — they're driven by
*liquidations*. Price drifts into a zone where thousands of leveraged positions get force-closed,
each liquidation pushes price further, which triggers the next batch, and in seconds a quiet
market becomes a cascade. Everyone sees it on the chart afterward. Almost nobody sees the map
beforehand.

The map exists. Every open position has a liquidation price. Cluster them and you get a terrain:
dense walls of long liquidations sitting below price, short liquidations stacked above. When price
is a few percent from a wall, the cascade isn't random — it's loaded. The only question is whether
something pulls the trigger.

Orbperps reads that terrain.

It builds the **Orb** — a 360° liquidation map of a market — and runs it through a GPU model that
forecasts the **cascade**: the probability it ignites, the *trigger distance* (how far price must
move to set it off), the expected magnitude, and the direction (a long-liquidation flush down or a
short squeeze up). An agent then turns that forecast into a plain read you can act on.

You stop reacting to liquidation wicks. You start seeing where they're loaded.

---

## How it works

```
   market state (price, funding, OI, volatility)
              │
              ▼
   ┌────────────────────────────┐
   │      Liquidation Map        │   cluster open positions by liq price:
   │   long walls below price,    │   size at each level → a terrain
   │   short walls above price    │
   └──────────────┬─────────────┘
                  │  the Orb (360° map)
   ┌──────────────▼─────────────┐
   │     Cascade Model (GPU)      │   given the map + price + volatility →
   │  ignition probability,        │   cascade probability, trigger distance,
   │  trigger distance, magnitude  │   magnitude, direction
   └──────────────┬─────────────┘
                  │  CascadeForecast
   ┌──────────────▼─────────────┐
   │          Agent (LLM)         │   reads the forecast + the nearest wall,
   │  plain-language read + stance │   emits a stance and what would trigger it
   └────────────────────────────┘
```

---

## The Orb

The Orb is a market's liquidation terrain, computed live.

Every leveraged position carries a liquidation price set by its entry and leverage. Orbperps
aggregates open interest into **clusters** along the price axis — walls of long liquidations
beneath the current price (which, if hit, cascade *down*) and short liquidations above (which
cascade *up* into a squeeze). Each wall has a **distance** from price and a **density** (how much
size sits there).

The single most important number the Orb produces is the **nearest loaded wall**: the closest
dense cluster and how far price has to travel to reach it. A 40%-of-OI long wall 2% below price is
a very different market than the same wall 12% away.

---

## The cascade forecast

The GPU model takes the Orb plus price and volatility and produces a structured forecast:

```json
{
  "symbol": "SOL-PERP",
  "cascade_probability": 0.71,
  "direction": "down",
  "trigger_distance_pct": 2.3,
  "expected_magnitude_pct": 6.8,
  "nearest_wall": { "side": "long", "distance_pct": 2.3, "density": 0.41 },
  "pressure": 0.66,
  "device": "cuda",
  "latency_ms": 3.6
}
```

- **cascade_probability** — likelihood a liquidation cascade ignites in the near term
- **direction** — `down` (long flush) or `up` (short squeeze)
- **trigger_distance_pct** — how far price must move to reach the nearest loaded wall
- **expected_magnitude_pct** — estimated size of the move if it ignites
- **pressure** — a 0–1 composite of how loaded and how close the terrain is
- **nearest_wall** — the cluster that matters most right now

---

## Quickstart

### Docker

```bash
git clone https://github.com/Orbperps/Orbperps.git
cd Orbperps
cp .env.example .env
docker compose up
```

Console: http://localhost:3000 · API: http://localhost:5001

### Manual

```bash
cd backend && pip install -e . && python run.py
cd frontend && npm install && npm run dev
```

---

## Configuration

```env
LLM_API_KEY=your_key
LLM_MODEL_NAME=claude-sonnet-4-6
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com

ORB_DEVICE=auto                    # auto | cuda | cpu
MAP_LEVELS=24                      # liquidation-map resolution (price buckets)
CASCADE_ALERT_THRESHOLD=0.6
```

---

## API reference

| Method | Endpoint | Body / Params | Returns |
|--------|----------|---------------|---------|
| `POST` | `/api/forecast` | `{symbol}` | cascade forecast |
| `POST` | `/api/read` | `{symbol}` | agent stance + forecast |
| `GET`  | `/api/orb/<symbol>` | — | the full liquidation map (walls) |
| `GET`  | `/api/scan` | — | every market ranked by cascade pressure |
| `GET`  | `/api/model` | — | model config + device |

---

## GPU acceleration

The cascade model runs against a thin tensor backend. With a CUDA-capable GPU and PyTorch
present, the forecast runs on the GPU; otherwise it falls back to a vectorized NumPy path
automatically — no flag, no code change. Every forecast reports the `device` that produced it. The
GPU path exists to recompute the Orb and the cascade forecast across every market on each block.

---

## Project structure

```
orbperps/
├── backend/
│   ├── app/
│   │   ├── api/        # forecast, read, orb, scan, model endpoints
│   │   ├── models/     # CascadeForecast, Wall
│   │   ├── services/   # market data, liquidation map, cascade model (GPU), orb engine, agent
│   │   └── utils/      # logger, cache, rate limiter, retry, helpers
│   └── scripts/        # benchmark, forecast a cascade
├── frontend/           # Vue console: orb map, scan, model
└── tests/
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT — see [LICENSE](LICENSE).

---

<div align="center">
<sub>Built on Solana. The cascade isn't random. It's loaded.</sub>
</div>
