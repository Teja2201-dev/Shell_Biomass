"""
Centralized configuration for the Groundnut Shell Biomass Flask application.
"""

import os
import secrets

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "01_FRONTEND")

FEATURES = [
    "mean_temperature_C",
    "mean_relative_humidity_pct",
    "mean_root_zone_soil_wetness",
    "annual_precipitation_mm",
    "mean_ndvi",
    "mean_evi",
    "ndvi_std",
    "evi_std",
    "valid_observations",
]

FEATURE_NAMES = {
    "mean_temperature_C": "Mean Temperature (°C)",
    "mean_relative_humidity_pct": "Relative Humidity (%)",
    "mean_root_zone_soil_wetness": "Root Zone Soil Moisture",
    "annual_precipitation_mm": "Annual Precipitation (mm)",
    "mean_ndvi": "Mean NDVI (Vegetation Greenness)",
    "mean_evi": "Mean EVI (Enhanced Canopy)",
    "ndvi_std": "NDVI Seasonal Variability",
    "evi_std": "EVI Seasonal Variability",
    "valid_observations": "Satellite Clean Observations",
}

TARGET = "estimated_shell_biomass_kg_ha"


class Config:
    """Base configuration shared across all environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DEBUG = False
    TESTING = False
    TEMPLATES_AUTO_RELOAD = False
    EAGER_LOAD_ML = False

    PROJECT_ROOT = PROJECT_ROOT
    TEMPLATE_FOLDER = os.path.join(FRONTEND_DIR, "templates")
    STATIC_FOLDER = os.path.join(FRONTEND_DIR, "static")

    DATA_PATH = os.path.join(
        PROJECT_ROOT, "data", "processed", "groundnut_biomass_dataset_2000_2017.csv"
    )
    MODEL_PATH = os.path.join(PROJECT_ROOT, "04_MODELS", "hybrid_biomass_model.pkl")
    COMPARISON_CSV = os.path.join(
        PROJECT_ROOT, "outputs", "model_comparison_results.csv"
    )
    SHAP_CSV = os.path.join(PROJECT_ROOT, "outputs", "shap_detailed_analysis.csv")
    FIGURES_DIR = os.path.join(PROJECT_ROOT, "figures")
    OUTPUTS_DIR = os.path.join(PROJECT_ROOT, "outputs")
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH",
        os.path.join(PROJECT_ROOT, "data", "database", "groundnut_biomass.db"),
    )

    FEATURES = FEATURES
    FEATURE_NAMES = FEATURE_NAMES
    TARGET = TARGET


class DevelopmentConfig(Config):
    """Local development configuration."""

    DEBUG = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    TEMPLATES_AUTO_RELOAD = True


class ProductionConfig(Config):
    """Production deployment configuration."""

    DEBUG = False
    TESTING = False
    TEMPLATES_AUTO_RELOAD = False


class TestingConfig(Config):
    """Isolated automated testing configuration."""

    TESTING = True
    DEBUG = False
    TEMPLATES_AUTO_RELOAD = False
    SECRET_KEY = "test-secret-key"


CONFIG_BY_NAME = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}


def get_config(config_name=None):
    """Return the configuration class matching an explicit name, FLASK_ENV, or APP_ENV."""
    name = (
        config_name
        or os.environ.get("FLASK_ENV")
        or os.environ.get("APP_ENV")
        or "default"
    ).strip().lower()
    return CONFIG_BY_NAME.get(name, DevelopmentConfig)
