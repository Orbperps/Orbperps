from flask import Blueprint, jsonify
from app.services.registry import engine
from app.config import Config

bp = Blueprint("orb", __name__)


@bp.get("/<symbol>")
def get_orb(symbol: str):
    symbol = symbol.upper()
    if symbol not in Config.SUPPORTED_MARKETS:
        return jsonify({"error": f"Unsupported: {symbol}"}), 400
    try:
        return jsonify(engine.build_orb(symbol).to_dict())
    except Exception as e:
        return jsonify({"error": str(e)}), 500
