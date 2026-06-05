from dataclasses import dataclass
import httpx

from app.config import Config
from app.services.cascade_model import CascadeForecast
from app.utils.logger import get_logger
from app.utils.retry import retry
from app.utils.rate_limiter import llm_limiter
from app.utils.helpers import trim_context

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are Orbperps — an analyst that reads liquidation terrain on Solana perps.

You are given a cascade forecast: cascade probability, direction (down = long flush, up = short
squeeze), trigger distance (how far price must move to hit the nearest loaded wall), expected
magnitude, pressure, and the nearest wall. Translate it into a clear, disciplined read.

Rules:
- High cascade probability + small trigger distance = imminent; say so plainly.
- A loaded wall far from price is potential energy, not an imminent event — distinguish them.
- Be specific about direction and what would pull the trigger (a move toward the wall).
- This is risk analysis, not financial advice.

Respond ONLY in this format:
STANCE: [one short phrase, e.g. "loaded long flush below" / "squeeze risk above" / "neutral terrain"]
URGENCY: [imminent/elevated/latent/low]
READ: [2-3 sentences citing probability, direction, trigger distance, magnitude]
TRIGGER: [one sentence: what move sets it off]"""


@dataclass
class Read:
    stance: str
    urgency: str
    read: str
    trigger: str
    raw: str

    def to_dict(self) -> dict:
        return {"stance": self.stance, "urgency": self.urgency, "read": self.read, "trigger": self.trigger}


class OrbAgent:
    def __init__(self, config: type = Config):
        self._api_key = config.LLM_API_KEY
        self._base_url = config.LLM_BASE_URL.rstrip("/")
        self._model = config.LLM_MODEL_NAME
        self._http = httpx.Client(timeout=60.0)

    def close(self) -> None:
        self._http.close()

    @retry(max_attempts=3, delay=2.0)
    def read(self, fc: CascadeForecast) -> Read:
        llm_limiter.acquire()
        nw = fc.nearest_wall or {}
        user_msg = (
            f"Market: {fc.symbol}\n"
            f"Cascade probability: {fc.cascade_probability:.2f}\n"
            f"Direction: {fc.direction}\n"
            f"Trigger distance: {fc.trigger_distance_pct:.2f}% to nearest wall\n"
            f"Expected magnitude: {fc.expected_magnitude_pct:.2f}%\n"
            f"Pressure: {fc.pressure:.2f}\n"
            f"Nearest wall: {nw.get('side','?')} side, {nw.get('distance_pct','?')}% away, "
            f"density {nw.get('density','?')}\n\n"
            f"Give the read."
        )
        user_msg = trim_context(user_msg, max_tokens=1500)

        is_anthropic = "anthropic" in self._base_url
        if is_anthropic:
            payload = {"model": self._model, "max_tokens": 400, "system": SYSTEM_PROMPT,
                       "messages": [{"role": "user", "content": user_msg}]}
            headers = {"x-api-key": self._api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
            resp = self._http.post(f"{self._base_url}/messages", headers=headers, json=payload)
        else:
            payload = {"model": self._model, "max_tokens": 400,
                       "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]}
            headers = {"Authorization": f"Bearer {self._api_key}", "content-type": "application/json"}
            resp = self._http.post(f"{self._base_url}/chat/completions", headers=headers, json=payload)

        resp.raise_for_status()
        data = resp.json()
        raw = data["content"][0]["text"] if is_anthropic else data["choices"][0]["message"]["content"]
        return self._parse(raw)

    def _parse(self, raw: str) -> Read:
        stance, urgency, read, trigger = "", "", "", ""
        for line in raw.strip().split("\n"):
            line = line.strip()
            if line.startswith("STANCE:"): stance = line.split(":", 1)[1].strip()
            elif line.startswith("URGENCY:"): urgency = line.split(":", 1)[1].strip()
            elif line.startswith("READ:"): read = line.split(":", 1)[1].strip()
            elif line.startswith("TRIGGER:"): trigger = line.split(":", 1)[1].strip()
        return Read(stance=stance, urgency=urgency, read=read, trigger=trigger, raw=raw)
