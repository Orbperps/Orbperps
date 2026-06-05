#!/usr/bin/env python3
"""Benchmark the cascade engine across scenarios: latency, device, forecast."""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from unittest.mock import MagicMock
from app.services.market_data import MarketDataService, MarketState
from app.services.orb_engine import OrbEngine
from app.services.tensor_backend import active_device
from app.config import Config
from app.utils.helpers import annualized_funding


def state(symbol, price, vol, oi_l, oi_s, lev_l=8.0, lev_s=6.0):
    fr = 0.0002
    return MarketState(symbol=symbol, price=price, funding_rate_8h=fr,
                       funding_rate_ann=annualized_funding(fr), volatility_pct=vol,
                       open_interest_long=oi_l, open_interest_short=oi_s,
                       avg_long_leverage=lev_l, avg_short_leverage=lev_s)


def main():
    print("\nOrbperps Benchmark\n" + "=" * 60)
    print(f"Cascade device: {active_device(Config)}\n")

    market = MagicMock(spec=MarketDataService)
    engine = OrbEngine(market_data=market)

    scenarios = {
        # loaded long flush: heavy longs, high leverage, high vol
        "SOL-PERP": state("SOL-PERP", 150, 6.0, 150_000, 60_000, lev_l=15.0, lev_s=5.0),
        # short squeeze: heavy shorts, high lev shorts
        "BTC-PERP": state("BTC-PERP", 68000, 4.0, 60_000, 150_000, lev_l=5.0, lev_s=14.0),
        # calm balanced
        "ETH-PERP": state("ETH-PERP", 3500, 1.5, 100_000, 100_000, lev_l=4.0, lev_s=4.0),
    }

    from app.utils.cache import forecast_cache
    lat = []
    for sym, st in scenarios.items():
        market.get_state.return_value = st
        forecast_cache.clear()
        t0 = time.perf_counter()
        fc = engine.forecast(sym)
        dt = (time.perf_counter() - t0) * 1000
        lat.append(dt)
        nw = fc.nearest_wall
        print(f"{sym:<10} cascade={fc.cascade_probability:.2f} {fc.direction:<8} "
              f"trigger={fc.trigger_distance_pct:.1f}% mag={fc.expected_magnitude_pct:.1f}% "
              f"pressure={fc.pressure:.2f} | nearest={nw.get('side')}@{nw.get('distance_pct')}% | {dt:.2f}ms")

    print("\n" + "=" * 60)
    print(f"Avg latency: {sum(lat)/len(lat):.2f}ms  (device: {active_device(Config)})")
    print("\nDone\n")


if __name__ == "__main__":
    main()
