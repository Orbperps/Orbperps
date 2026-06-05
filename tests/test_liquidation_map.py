import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.market_data import MarketState
from app.services.liquidation_map import LiquidationMapper
from app.utils.helpers import annualized_funding


def state(price=150, oi_l=120_000, oi_s=90_000, lev_l=8.0, lev_s=6.0):
    fr = 0.0002
    return MarketState(symbol="SOL-PERP", price=price, funding_rate_8h=fr,
                       funding_rate_ann=annualized_funding(fr), volatility_pct=3.0,
                       open_interest_long=oi_l, open_interest_short=oi_s,
                       avg_long_leverage=lev_l, avg_short_leverage=lev_s)


def test_long_walls_below_price():
    orb = LiquidationMapper().build(state(price=150))
    assert all(w.price_level < 150 for w in orb.long_walls)
    assert all(w.side == "long" for w in orb.long_walls)


def test_short_walls_above_price():
    orb = LiquidationMapper().build(state(price=150))
    assert all(w.price_level > 150 for w in orb.short_walls)
    assert all(w.side == "short" for w in orb.short_walls)


def test_densities_reflect_oi_split():
    # heavy longs → long walls hold more total density than short walls
    orb = LiquidationMapper().build(state(oi_l=180_000, oi_s=20_000))
    long_total = sum(w.density for w in orb.long_walls)
    short_total = sum(w.density for w in orb.short_walls)
    assert long_total > short_total


def test_higher_leverage_closer_walls():
    low_lev = LiquidationMapper().build(state(lev_l=3.0))
    high_lev = LiquidationMapper().build(state(lev_l=20.0))
    # higher leverage → nearest long wall is closer to price
    near_low = min(w.distance_pct for w in low_lev.long_walls)
    near_high = min(w.distance_pct for w in high_lev.long_walls)
    assert near_high < near_low


def test_nearest_wall_is_closest():
    orb = LiquidationMapper().build(state())
    nearest = orb.nearest_wall
    all_walls = orb.long_walls + orb.short_walls
    assert nearest.distance_pct == min(w.distance_pct for w in all_walls)


def test_total_density_approx_one():
    orb = LiquidationMapper().build(state())
    total = sum(w.density for w in orb.long_walls) + sum(w.density for w in orb.short_walls)
    assert 0.95 <= total <= 1.05
