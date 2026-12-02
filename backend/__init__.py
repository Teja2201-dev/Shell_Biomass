"""
Backend Package & Flask Application Factory for AI-Based Post-Harvest Groundnut Biomass System.
"""

import os
from typing import Any, Mapping, Optional

from flask import Flask

from backend.config import TestingConfig, get_config
from backend.extensions import get_ml_state
from backend.routes import register_blueprints
from backend.utils.error_handlers import register_error_handlers


def create_app(
    test_config: Optional[Mapping[str, Any]] = None,
    config_name: Optional[str] = None,
) -> Flask:
    """
    Create and configure a modular Flask application instance.

    Initialization of datasets, serialized ML models, and TreeSHAP explainers is
    deferred until first route access unless ``EAGER_LOAD_ML=True`` is configured,
    keeping module import and factory creation side-effect free.
    """
    if test_config and test_config.get("TESTING") and config_name is None:
        config_cls = TestingConfig
    else:
        config_cls = get_config(config_name)

    app = Flask(
        __name__,
        template_folder=config_cls.TEMPLATE_FOLDER,
        static_folder=config_cls.STATIC_FOLDER,
    )
    app.config.from_object(config_cls)

    if not app.config.get("TESTING"):
        env_db_path = os.environ.get("DATABASE_PATH")
        if env_db_path:
            app.config["DATABASE_PATH"] = env_db_path
        env_secret = os.environ.get("SECRET_KEY")
        if env_secret:
            app.config["SECRET_KEY"] = env_secret

    if test_config:
        app.config.from_mapping(test_config)

    app.extensions["biomass_state"] = None

    register_blueprints(app)
    register_error_handlers(app)

    if app.config.get("EAGER_LOAD_ML"):
        get_ml_state(app)

    return app
