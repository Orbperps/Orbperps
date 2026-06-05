from typing import Optional

from app.config import Config
from app.services.market_data import MarketDataService
from app.services.liquidation_map import LiquidationMapper, Orb
from app.services.cascade_model import CascadeModel, CascadeForecast
from app.utils.logger import get_logger
from app.utils.cache import forecast_cache

logger = get_logger(__name__)


class OrbEngine:
    """Orchestrates: market state → liquidation map (Orb) → cascade forecast."""

    def __init__(self, market_data: Optional[MarketDataService] = None, config: type = Config):
        self._market = market_data or MarketDataService(config)
        self._mapper = LiquidationMapper(config)
        self._model = CascadeModel(config)
        self._config = config

    def build_orb(self, symbol: str) -> Orb:
        state = self._market.get_state(symbol)
        if not state:
            raise ValueError(f"No market data for {symbol}")
        return self._mapper.build(state)

    def forecast(self, symbol: str) -> CascadeForecast:
        cached = forecast_cache.get(f"fc:{symbol}")
        if cached:
            return cached
        state = self._market.get_state(symbol)
        if not state:
            raise ValueError(f"No market data for {symbol}")
        orb = self._mapper.build(state)
        fc = self._model.forecast(orb, state)
        forecast_cache.set(f"fc:{symbol}", fc)
        logger.info(
            f"Forecast {symbol}: cascade={fc.cascade_probability:.2f} {fc.direction} "
            f"trigger={fc.trigger_distance_pct:.1f}% mag={fc.expected_magnitude_pct:.1f}% "
            f"{fc.latency_ms:.1f}ms [{fc.device}]"
        )
        return fc

    def scan(self) -> list[CascadeForecast]:
        out = []
        for symbol in self._config.SUPPORTED_MARKETS:
            try:
                out.append(self.forecast(symbol))
            except Exception as e:
                logger.warning(f"Scan failed for {symbol}: {e}")
        out.sort(key=lambda f: f.pressure, reverse=True)
        return out

    def model_config(self) -> dict:
        from app.services.tensor_backend import active_device
        return {
            "map_levels": self._config.MAP_LEVELS,
            "device": active_device(self._config),
            "alert_threshold": self._config.CASCADE_ALERT_THRESHOLD,
        }
