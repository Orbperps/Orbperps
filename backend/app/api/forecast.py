from flask import Blueprint, jsonify, request
from app.services.registry import engine, agent
from app.config import Config
from app.utils.logger import get_logger

bp = Blueprint("forecast", __name__)
logger = get_logger(__name__)


@bp.post("/forecast")
def forecast():
    body = request.get_json(silent=True) or {}
    symbol = body.get("symbol", "SOL-PERP").upper()
    if symbol not in Config.SUPPORTED_MARKETS:
        return jsonify({"error": f"Unsupported market: {symbol}"}), 400
    try:
        return jsonify(engine.forecast(symbol).to_dict())
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        logger.error(f"Forecast error: {e}")
        return jsonify({"error": str(e)}), 500


@bp.post("/read")
def read():
    body = request.get_json(silent=True) or {}
    symbol = body.get("symbol", "SOL-PERP").upper()
    if symbol not in Config.SUPPORTED_MARKETS:
        return jsonify({"error": f"Unsupported market: {symbol}"}), 400
    try:
        fc = engine.forecast(symbol)
        r = agent.read(fc)
        return jsonify({"symbol": symbol, "read": r.to_dict(), "forecast": fc.to_dict()})
    except Exception as e:
        logger.error(f"Read error: {e}")
        return jsonify({"error": str(e)}), 500


@bp.get("/scan")
def scan():
    items = engine.scan()
    return jsonify({"forecasts": [f.to_dict() for f in items]})


@bp.get("/model")
def model():
    return jsonify(engine.model_config())
