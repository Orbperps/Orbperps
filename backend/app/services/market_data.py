import time
from dataclasses import dataclass, field
from typing import Optional
import httpx

from app.config import Config
from app.utils.logger import get_logger
from app.utils.retry import retry
from app.utils.cache import price_cache
from app.utils.rate_limiter import coingecko_limiter
from app.utils.helpers import annualized_funding

logger = get_logger(__name__)

COINGECKO_IDS = {
    "SOL": "solana", "BTC": "bitcoin", "ETH": "ethereum",
    "WIF": "dogwifcoin", "BONK": "bonk", "JUP": "jupiter-exchange-solana",
    "JTO": "jito-governance-token",
}


@dataclass
class MarketState:
    symbol: str
    price: float
    funding_rate_8h: float
    funding_rate_ann: float
    volatility_pct: float
    open_interest_long: float
    open_interest_short: float
    avg_long_leverage: float
    avg_short_leverage: float
    timestamp: float = field(default_factory=time.time)

    @property
    def oi_imbalance(self) -> float:
        total = self.open_interest_long + self.open_interest_short
        return 0.0 if total == 0 else (self.open_interest_long - self.open_interest_short) / total

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol, "price": self.price,
            "funding_rate_8h": self.funding_rate_8h, "funding_rate_ann": self.funding_rate_ann,
            "volatility_pct": self.volatility_pct,
            "open_interest_long": self.open_interest_long,
            "open_interest_short": self.open_interest_short,
            "oi_imbalance": self.oi_imbalance,
            "avg_long_leverage": self.avg_long_leverage,
            "avg_short_leverage": self.avg_short_leverage,
            "timestamp": self.timestamp,
        }


class MarketDataService:
    def __init__(self, config: type = Config):
        self._cg_base = config.COINGECKO_BASE_URL
        self._cg_key = config.COINGECKO_API_KEY
        self._http = httpx.Client(timeout=15.0)

    def close(self) -> None:
        self._http.close()

    @retry(max_attempts=3, delay=1.0)
    def get_price(self, symbol: str) -> Optional[float]:
        base = symbol.replace("-PERP", "")
        cached = price_cache.get(f"price:{base}")
        if cached: return cached
        cg_id = COINGECKO_IDS.get(base)
        if not cg_id: return None
        coingecko_limiter.wait_and_acquire()
        headers = {"x-cg-demo-api-key": self._cg_key} if self._cg_key else {}
        resp = self._http.get(f"{self._cg_base}/simple/price",
                              params={"ids": cg_id, "vs_currencies": "usd"}, headers=headers)
        resp.raise_for_status()
        price = resp.json().get(cg_id, {}).get("usd")
        if price:
            price_cache.set(f"price:{base}", float(price))
        return float(price) if price else None

    @retry(max_attempts=3, delay=1.0)
    def get_state(self, symbol: str) -> Optional[MarketState]:
        price = self.get_price(symbol) or 0.0
        fr = 0.0002
        return MarketState(
            symbol=symbol, price=price,
            funding_rate_8h=fr, funding_rate_ann=annualized_funding(fr),
            volatility_pct=3.0,
            open_interest_long=price * 120_000, open_interest_short=price * 90_000,
            avg_long_leverage=8.0, avg_short_leverage=6.0,
        )
