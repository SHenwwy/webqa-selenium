from __future__ import annotations

from selenium.webdriver.common.by import By

from .base import BasePage


class LoginPage(BasePage):
    path = "/login"

    USERNAME = (By.ID, "username")
    PASSWORD = (By.ID, "password")
    SUBMIT = (By.CSS_SELECTOR, "[data-test='login-submit']")
    ERROR = (By.ID, "login-error")

    def login(self, username: str, password: str) -> LoginPage:
        self.type(self.USERNAME, username)
        self.type(self.PASSWORD, password)
        self.click(self.SUBMIT)
        return self

    def error_text(self) -> str:
        return self.text(self.ERROR)
