from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from .base import BasePage


class CartPage(BasePage):
    path = "/cart"

    ROWS = (By.CSS_SELECTOR, "tr.cart-row")
    TOTAL = (By.ID, "cart-total")
    EMPTY = (By.ID, "cart-empty")

    def lines(self) -> list[dict]:
        lines = []
        for row in self.find_all(self.ROWS):
            lines.append(
                {
                    "sku": row.get_attribute("data-sku"),
                    "name": row.find_element(By.CSS_SELECTOR, ".name").text,
                    "qty": int(row.find_element(By.CSS_SELECTOR, ".qty").text),
                    "line_total": float(row.find_element(By.CSS_SELECTOR, ".line-total").text.lstrip("$")),
                }
            )
        return lines

    def total(self) -> float:
        return float(self.text(self.TOTAL).lstrip("$"))

    def is_empty(self) -> bool:
        return self.is_visible(self.EMPTY)

    def remove(self, sku: str) -> None:
        self.click((By.CSS_SELECTOR, f"tr.cart-row[data-sku='{sku}'] button.remove"))
        gone = (By.CSS_SELECTOR, f"tr.cart-row[data-sku='{sku}']")
        self.wait_until(EC.invisibility_of_element_located(gone), f"line {sku} to be removed")
