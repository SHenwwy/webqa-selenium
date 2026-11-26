"""BasePage: explicit waits and stale-element-safe actions shared by every page object."""

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    ElementNotInteractableException,
    NoSuchElementException,
    StaleElementReferenceException,
)
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

Locator = tuple[str, str]
T = TypeVar("T")

# Failures that usually mean "the page is mid-update, try again", not "the test is wrong".
_TRANSIENT = (
    StaleElementReferenceException,
    ElementClickInterceptedException,
    ElementNotInteractableException,
)


class BasePage:
    path = "/"

    def __init__(self, driver: WebDriver, base_url: str, timeout: float = 10.0) -> None:
        self.driver = driver
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    # --- navigation -------------------------------------------------------------------------
    def open(self, path: str | None = None):
        self.driver.get(self.base_url + (path or self.path))
        return self

    def wait_for_url_contains(self, fragment: str) -> None:
        self.wait_until(EC.url_contains(fragment), f"URL to contain {fragment!r}")

    # --- waiting ----------------------------------------------------------------------------
    def wait_until(
        self, condition: Callable[[WebDriver], T], message: str, timeout: float | None = None
    ) -> T:
        wait = WebDriverWait(self.driver, timeout or self.timeout, ignored_exceptions=_TRANSIENT)
        return wait.until(condition, message=f"timed out waiting for {message}")

    # --- finding ----------------------------------------------------------------------------
    def find(self, locator: Locator) -> WebElement:
        return self.wait_until(EC.visibility_of_element_located(locator), f"{locator} to be visible")

    def find_all(self, locator: Locator) -> list[WebElement]:
        return self.driver.find_elements(*locator)

    def is_visible(self, locator: Locator) -> bool:
        try:
            return self.driver.find_element(*locator).is_displayed()
        except (NoSuchElementException, StaleElementReferenceException):
            return False

    def text(self, locator: Locator) -> str:
        return self.find(locator).text

    # --- acting -----------------------------------------------------------------------------
    def click(self, locator: Locator) -> None:
        """Click once the element is present, visible, enabled and not covered; retries through
        re-renders (stale references) instead of failing on the first race."""

        def attempt(driver: WebDriver) -> bool:
            element = driver.find_element(*locator)
            if not (element.is_displayed() and element.is_enabled()):
                return False
            element.click()
            return True

        self.wait_until(attempt, f"{locator} to be clickable")

    def type(self, locator: Locator, text: str, clear: bool = True) -> None:
        def attempt(driver: WebDriver) -> bool:
            element = driver.find_element(*locator)
            if not element.is_displayed():
                return False
            if clear:
                element.clear()
            element.send_keys(text)
            return True

        self.wait_until(attempt, f"{locator} to accept input")
