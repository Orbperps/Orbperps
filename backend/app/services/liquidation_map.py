"""
The Orb — a market's liquidation terrain.

Open interest is distributed into liquidation 'walls' along the price axis: long positions
liquidate BELOW price (cascade down), shorts liquidate ABOVE price (cascade up). Each wall has a
distance from price (as a fraction) and a density (share of total OI sitting there).

Without per-position on-chain data we model the distribution: liquidation price ≈ entry adjusted
by leverage, and leverage is spread so most size clusters within a few percent of price (where
most leverage actually sits) with a thinning tail further out. The cascade model reads this map.
"""
import math
from dataclasses import dataclass, field

from app.config import Config
from app.services.market_data import MarketState
from app.utils.helpers import safe_div


@dataclass
class Wall:
    side: str            # "long" (below price) | "short" (above price)
    distance_pct: float  # signed-magnitude distance from price (positive number)
    price_level: float
    density: float       # share of total OI in [0, 1]

    def to_dict(self) -> dict:
        return {
            "side": self.side,
            "distance_pct": round(self.distance_pct, 4),
            "price_level": round(self.price_level, 6),
            "density": round(self.density, 4),
        }


@dataclass
class Orb:
    symbol: str
    price: float
    long_walls: list[Wall]
    short_walls: list[Wall]

    @property
    def nearest_wall(self) -> Wall | None:
        walls = self.long_walls + self.short_walls
        return min(walls, key=lambda w: w.distance_pct) if walls else None

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "price": self.price,
            "long_walls": [w.to_dict() for w in self.long_walls],
            "short_walls": [w.to_dict() for w in self.short_walls],
            "nearest_wall": self.nearest_wall.to_dict() if self.nearest_wall else None,
        }


class LiquidationMapper:
    def __init__(self, config: type = Config):
        self._levels = config.MAP_LEVELS

    def _walls(self, side: str, price: float, oi_share: float, avg_leverage: float) -> list[Wall]:
        """
        Build liquidation walls for one side. Liquidation distance for a position at leverage L is
        ~1/L. We spread leverage around the average so size clusters near ~1/avg_leverage from
        price and thins out. Densities sum to oi_share (this side's portion of total OI).
        """
        n = self._levels // 2
        base_dist = 1.0 / max(2.0, avg_leverage)   # nearest meaningful liq cluster (fraction)
        walls: list[Wall] = []
        raw = []
        for i in range(1, n + 1):
            # distance grows outward; density follows a decaying lognormal-ish curve peaking near base_dist
            dist = base_dist * (0.5 + i * 0.5)      # 0.75*base ... outward
            peak = base_dist
            weight = math.exp(-((dist - peak) ** 2) / (2 * (peak * 0.9) ** 2))
            raw.append((dist, weight))
        total_w = sum(w for _, w in raw) or 1.0
        for dist, weight in raw:
            density = oi_share * weight / total_w
            level = price * (1 - dist) if side == "long" else price * (1 + dist)
            walls.append(Wall(side=side, distance_pct=dist * 100, price_level=level, density=density))
        return walls

    def build(self, state: MarketState) -> Orb:
        total_oi = state.open_interest_long + state.open_interest_short
        long_share = safe_div(state.open_interest_long, total_oi, 0.5)
        short_share = safe_div(state.open_interest_short, total_oi, 0.5)
        long_walls = self._walls("long", state.price, long_share, state.avg_long_leverage)
        short_walls = self._walls("short", state.price, short_share, state.avg_short_leverage)
        return Orb(symbol=state.symbol, price=state.price,
                   long_walls=long_walls, short_walls=short_walls)
