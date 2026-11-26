from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

from .base import BasePage

# One atomic snapshot of the table. Reading cell by cell with WebElements races with the page's
# re-renders and raises StaleElementReferenceException; a single script cannot be interleaved.
_ROWS_JS = """
return Array.from(document.querySelectorAll('#products-body tr.product-row')).map(tr => ({
  sku: tr.dataset.sku,
  name: tr.querySelector('.name').textContent.trim(),
  category: tr.querySelector('.category').textContent.trim(),
  price: parseFloat(tr.querySelector('.price').textContent.replace('$', ''))
}));
"""


class ProductsPage(BasePage):
    path = "/products"

    READY = (By.CSS_SELECTOR, "#products-body[data-state='ready']")
    SEARCH = (By.ID, "search")
    CATEGORY = (By.ID, "category")
    SORT = (By.ID, "sort-price")
    EMPTY = (By.ID, "empty-state")
    RESULT_COUNT = (By.ID, "result-count")
    CART_COUNT = (By.ID, "cart-count")
    LOGOUT = (By.ID, "logout")
    TITLE = (By.ID, "page-title")

    def wait_loaded(self) -> ProductsPage:
        """Wait for the table to finish loading. The app flips data-state to 'loading' the moment a
        filter changes, so this never matches a stale 'ready' from before the change."""
        self.wait_until(EC.presence_of_element_located(self.READY), "the product table to be ready")
        return self

    def search(self, term: str) -> ProductsPage:
        box = self.find(self.SEARCH)
        box.send_keys(Keys.CONTROL, "a")  # select all so typing replaces; fires real input events
        box.send_keys(term if term else Keys.BACKSPACE)
        return self.wait_loaded()

    def filter_category(self, value: str) -> ProductsPage:
        Select(self.find(self.CATEGORY)).select_by_value(value)
        return self.wait_loaded()

    def toggle_price_sort(self) -> ProductsPage:
        self.click(self.SORT)
        return self.wait_loaded()

    def rows(self) -> list[dict]:
        return self.driver.execute_script(_ROWS_JS)

    def names(self) -> list[str]:
        return [row["name"] for row in self.rows()]

    def result_count(self) -> int:
        return int(self.text(self.RESULT_COUNT))

    def cart_count(self) -> int:
        return int(self.text(self.CART_COUNT))

    def add_to_cart(self, sku: str) -> int:
        """Add one unit and return the new cart badge count once it has updated."""
        before = self.cart_count()
        self.click((By.CSS_SELECTOR, f"tr[data-sku='{sku}'] button.add-to-cart"))
        self.wait_until(lambda d: self.cart_count() > before, "the cart badge to increase")
        return self.cart_count()
