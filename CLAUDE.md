# Orbperps

## Overview
A GPU-accelerated **liquidation-cascade prediction engine** for Solana perpetuals. It builds the
**Orb** — a market's liquidation terrain (walls of long liquidations below price, shorts above) —
and a GPU model forecasts the cascade: probability it ignites, direction (long flush / short
squeeze), trigger distance, and expected magnitude. An LLM agent turns it into a plain read.

## Stack
- **Backend**: Python 3.11, Flask 3.0, NumPy (+ optional PyTorch/CUDA)
- **Frontend**: Vue 3 + Vite
- **AI**: Anthropic Claude (primary), DeepInfra (fallback)

## Pipeline (core)
market state → liquidation map (Orb) → cascade model (GPU) → forecast → agent

```
backend/app/services/
  tensor_backend.py   — GPU/CPU; proximity_weighted_density primitive (CUDA or NumPy) [core]
  market_data.py      — price, funding, OI, avg leverage per side
  liquidation_map.py  — the Orb: distribute OI into liq walls by distance + density [core]
  cascade_model.py    — pressure, ignition probability, direction, trigger dist, magnitude [core]
  orb_engine.py       — orchestrates build_orb() + forecast() + scan()
  agent.py            — LLM read of the forecast (stance, urgency, trigger)
  registry.py         — shared singletons
```

## The cascade math
- walls: liq distance ≈ 1/leverage; OI spread so most size clusters near ~1/avg_leverage from price
- pressure = proximity-weighted density (closer + denser walls = more loaded), GPU primitive
- cascade_probability = sigmoid(pressure scaled by volatility) — vol is the trigger
- direction = dominant near-field side (down = long flush, up = short squeeze)
- trigger_distance = nearest loaded wall; magnitude = chained density within ~2.5x that distance

## API
- `POST /api/forecast`     — `{symbol}` → cascade forecast
- `POST /api/read`         — `{symbol}` → agent stance + forecast
- `GET  /api/orb/<symbol>` — the full liquidation map (walls)
- `GET  /api/scan`         — markets ranked by pressure
- `GET  /api/model`        — config + device

## Dev
```bash
npm run dev      # both servers
pytest tests/ -v # no API keys, no GPU needed
python backend/scripts/benchmark.py  # loaded flush vs squeeze vs calm
```
Tests cover the tensor primitive, the liquidation map (walls below/above, leverage→distance,
OI→density), and the cascade model (direction, vol→probability, leverage→trigger).

## Note on git
Commits authored anonymously as the project (no personal contributor).
