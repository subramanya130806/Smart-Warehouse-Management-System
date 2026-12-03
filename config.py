"""
ECWMS - Electronics Components Warehouse Management System
Application configuration.

All runtime values are kept in one place so the deployment target
(local development machine, lab server, or a container) only needs
environment-variable overrides instead of code edits.
"""
import os

# Project root = directory that contains this file and the app/ package.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared by every environment."""

    # Secret key used for session signing / flash messages.
    # Override with an environment variable in production.
    SECRET_KEY = os.environ.get("ECWMS_SECRET_KEY", "dev-key-change-me-in-production")

    # SQLite database file stored inside the project directory so the
    # repository stays self-contained.  Override for a shared server DB.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "ECWMS_DATABASE_URI",
        "sqlite:///" + os.path.join(BASE_DIR, "ecwms.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Keep JSON API responses easy to read during debugging.
    JSON_SORT_KEYS = False

    # Number of rows shown per page in list views.
    ITEMS_PER_PAGE = 15

    # Barcode settings.
    BARCODE_HEIGHT_MM = 12          # physical bar height on printed labels
    LABEL_BATCH_LIMIT = 48          # max labels rendered per batch page


class DevelopmentConfig(Config):
    """Local development: verbose errors, auto-reload handled by run.py."""
    DEBUG = True


class TestingConfig(Config):
    """pytest: isolated temp database, no debug noise."""
    TESTING = True
    DEBUG = False


class ProductionConfig(Config):
    """Behind a real WSGI server (gunicorn run:app_gunicorn)."""
    DEBUG = False


# Convenience map used by run.py / gunicorn entry points.
CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name: str | None = None):
    """Return the config class selected by ECWMS_ENV (default: development)."""
    name = name or os.environ.get("ECWMS_ENV", "development")
    return CONFIGS.get(name, DevelopmentConfig)
