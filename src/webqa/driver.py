"""WebDriver factory."""

from __future__ import annotations

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.remote.webdriver import WebDriver

from .config import Settings


def make_driver(settings: Settings | None = None) -> WebDriver:
    """Create a Chrome driver. Browser console logs are captured so failures can attach them."""
    settings = settings or Settings.from_env()
    options = Options()
    if settings.chrome_binary:
        options.binary_location = settings.chrome_binary
    if settings.headless:
        options.add_argument("--headless=new")
    if settings.no_sandbox:
        options.add_argument("--no-sandbox")
    width, height = settings.window
    for arg in (f"--window-size={width},{height}", "--disable-gpu", "--disable-dev-shm-usage"):
        options.add_argument(arg)
    options.set_capability("goog:loggingPrefs", {"browser": "ALL"})

    service = Service(settings.chromedriver) if settings.chromedriver else Service()
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(30)
    return driver
