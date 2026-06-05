"""
The cascade model — forecasts a liquidation cascade from the Orb.

Given the liquidation terrain plus price and volatility, it computes:
  - pressure: proximity-weighted density of loaded walls (GPU primitive)
  - cascade_probability: sigmoid of pressure scaled by volatility (vol is the trigger)
  - direction: which side's walls dominate the near-field (down = long flush, up = squeeze)
  - trigger_distance_pct: distance to the nearest loaded wall
  - expected_magnitude_pct: how big the move is if the near walls chain-liquidate
"""
import math
from dataclasses import dataclass, field

from app.config import Config
from app.services.liquidation_map import Orb, Wall
from app.services.market_data import MarketState
from app.services.tensor_backend import proximity_weighted_density, sigmoid, active_device
from app.utils.helpers import clamp


@dataclass
class CascadeForecast:
    symbol: str
    cascade_probability: float
    direction: str           # "down" | "up" | "balanced"
    trigger_distance_pct: float
    expected_magnitude_pct: float
    pressure: float
    nearest_wall: dict
    device: str
    latency_ms: float = 0.0

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "cascade_probability": round(self.cascade_probability, 4),
            "direction": self.direction,
            "trigger_distance_pct": round(self.trigger_distance_pct, 4),
            "expected_magnitude_pct": round(self.expected_magnitude_pct, 4),
            "pressure": round(self.pressure, 4),
            "nearest_wall": self.nearest_wall,
            "device": self.device,
            "latency_ms": round(self.latency_ms, 3),
        }


class CascadeModel:
    def __init__(self, config: type = Config):
        self._config = config

    def forecast(self, orb: Orb, state: MarketState) -> CascadeForecast:
        import time
        t0 = time.perf_counter()

        long_d = [w.density for w in orb.long_walls]
        long_x = [w.distance_pct / 100 for w in orb.long_walls]
        short_d = [w.density for w in orb.short_walls]
        short_x = [w.distance_pct / 100 for w in orb.short_walls]

        # proximity-weighted loaded pressure per side (GPU primitive)
        down_pressure = proximity_weighted_density(long_d, long_x) if long_d else 0.0
        up_pressure = proximity_weighted_density(short_d, short_x) if short_d else 0.0
        pressure = clamp(down_pressure + up_pressure, 0.0, 1.0)

        # direction = dominant near-field side
        if abs(down_pressure - up_pressure) < 0.03:
            direction = "balanced"
        else:
            direction = "down" if down_pressure > up_pressure else "up"

        # volatility is the trigger: more vol → more likely price reaches a wall
        vol_factor = clamp(state.volatility_pct / 5.0, 0.2, 2.0)
        # logit: pressure scaled by vol, centered so ~0.5 pressure at avg vol ≈ moderate prob
        logit = (pressure * 6.0 - 2.2) * vol_factor
        cascade_probability = clamp(sigmoid(logit), 0.0, 1.0)

        nearest = orb.nearest_wall
        trigger_distance = nearest.distance_pct if nearest else 0.0

        # expected magnitude: chain through walls within ~2x the nearest distance, scaled by density
        near_cut = trigger_distance * 2.5 if nearest else 0.0
        chained = [w for w in (orb.long_walls + orb.short_walls) if w.distance_pct <= near_cut]
        chained_density = sum(w.density for w in chained)
        expected_magnitude = clamp(trigger_distance + chained_density * 18.0, 0.0, 40.0)

        latency = (time.perf_counter() - t0) * 1000
        return CascadeForecast(
            symbol=state.symbol,
            cascade_probability=cascade_probability,
            direction=direction,
            trigger_distance_pct=trigger_distance,
            expected_magnitude_pct=expected_magnitude,
            pressure=pressure,
            nearest_wall=nearest.to_dict() if nearest else {},
            device=active_device(self._config),
            latency_ms=latency,
        )
