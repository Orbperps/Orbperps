import logging, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

from flask import Flask, jsonify
from flask_cors import CORS
from app.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)


def create_app(config_class: type = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    app.json.ensure_ascii = False
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    logging.getLogger("werkzeug").setLevel(logging.WARNING)

    from app.api.forecast import bp as forecast_bp
    from app.api.orb import bp as orb_bp

    app.register_blueprint(forecast_bp, url_prefix="/api")
    app.register_blueprint(orb_bp, url_prefix="/api/orb")

    @app.route("/health")
    def health():
        from app.services.tensor_backend import active_device
        return jsonify({"status": "ok", "service": "orbperps", "device": active_device()})

    logger.info("Orbperps cascade engine initialized")
    return app
