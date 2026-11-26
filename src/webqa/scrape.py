"""Scrape the product table with Selenium: log in, wait for the async table, read it atomically.

Pointed at the bundled demo shop by default. To scrape another site, write page objects for it
(see ``webqa.pages``), and only scrape sites whose terms and robots.txt allow it.
"""

from __future__ import annotations

import csv
import io
import json

from selenium.webdriver.remote.webdriver import WebDriver

from .demo_app import PASSWORD, USERNAME
from .pages import LoginPage, ProductsPage

FIELDS = ("sku", "name", "category", "price")


def scrape_products(
    driver: WebDriver,
    base_url: str,
    username: str = USERNAME,
    password: str = PASSWORD,
    category: str | None = None,
    timeout: float = 10.0,
) -> list[dict]:
    LoginPage(driver, base_url, timeout).open().login(username, password)
    page = ProductsPage(driver, base_url, timeout)
    page.wait_for_url_contains("/products")
    page.wait_loaded()
    if category:
        page.filter_category(category)
    return page.rows()


def to_json(rows: list[dict]) -> str:
    return json.dumps(rows, indent=2)


def to_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows({**{f: row[f] for f in FIELDS}, "price": f"{row['price']:.2f}"} for row in rows)
    return buffer.getvalue()
