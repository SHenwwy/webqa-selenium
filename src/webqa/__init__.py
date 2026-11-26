"""webqa: Selenium QA framework with page objects, a pytest plugin, a scraper and a flake detector."""

from .config import Settings
from .driver import make_driver

__version__ = "0.1.0"

__all__ = ["Settings", "make_driver"]
