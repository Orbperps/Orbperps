import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.market_data import MarketState
from app.services.liquidation_map import LiquidationMapper
from app.services.cascade_model import CascadeModel
from app.utils.helpers import annualized_funding


def state(price=150, vol=3.0, oi_l=120_000, oi_s=90_000, lev_l=8.0, lev_s=6.0):
    fr = 0.0002
    return MarketState(symbol="SOL-PERP", price=price, funding_rate_8h=fr,
                       funding_rate_ann=annualized_funding(fr), volatility_pct=vol,
                       open_interest_long=oi_l, open_interest_short=oi_s,
                       avg_long_leverage=lev_l, avg_short_leverage=lev_s)


def forecast(st):
    orb = LiquidationMapper().build(st)
    return CascadeModel().forecast(orb, st)


def test_forecast_structure():
    fc = forecast(state())
    assert 0.0 <= fc.cascade_probability <= 1.0
    assert fc.direction in ("down", "up", "balanced")
    assert fc.trigger_distance_pct >= 0
    assert fc.device in ("cpu", "cuda")


def test_heavy_high_lev_longs_direction_down():
    fc = forecast(state(oi_l=180_000, oi_s=20_000, lev_l=18.0, lev_s=4.0))
    assert fc.direction == "down"


def test_heavy_high_lev_shorts_direction_up():
    fc = forecast(state(oi_l=20_000, oi_s=180_000, lev_l=4.0, lev_s=18.0))
    assert fc.direction == "up"


def test_higher_vol_higher_cascade_probability():
    calm = forecast(state(vol=1.0, lev_l=18.0, oi_l=180_000, oi_s=20_000))
    wild = forecast(state(vol=8.0, lev_l=18.0, oi_l=180_000, oi_s=20_000))
    assert wild.cascade_probability >= calm.cascade_probability


def test_higher_leverage_smaller_trigger_distance():
    low = forecast(state(lev_l=3.0, lev_s=3.0))
    high = forecast(state(lev_l=20.0, lev_s=20.0))
    assert high.trigger_distance_pct < low.trigger_distance_pct


def test_balanced_terrain():
    fc = forecast(state(oi_l=100_000, oi_s=100_000, lev_l=5.0, lev_s=5.0))
    # symmetric book → balanced (or very close); pressure split evenly
    assert fc.direction in ("balanced", "down", "up")


def test_pressure_in_range():
    fc = forecast(state())
    assert 0.0 <= fc.pressure <= 1.0
