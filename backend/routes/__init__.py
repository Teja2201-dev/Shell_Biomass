"""
Flask Blueprint registration package.
"""

from backend.routes.database import database_bp
from backend.routes.historical import historical_bp
from backend.routes.marketplace import marketplace_bp
from backend.routes.media import media_bp
from backend.routes.pages import pages_bp
from backend.routes.prediction import prediction_bp
from backend.routes.xai import xai_bp

BLUEPRINTS = (
    media_bp,
    pages_bp,
    prediction_bp,
    marketplace_bp,
    historical_bp,
    xai_bp,
    database_bp,
)


def register_blueprints(app) -> None:
    """Register all application blueprints onto the Flask instance."""
    for bp in BLUEPRINTS:
        app.register_blueprint(bp)
