import csv
import io
import json

from webqa.demo_app import PRODUCTS
from webqa.scrape import scrape_products, to_csv, to_json


def test_scrape_returns_every_product(driver, live_server):
    rows = scrape_products(driver, live_server)
    assert rows == [{k: p[k] for k in ("sku", "name", "category", "price")} for p in PRODUCTS]


def test_scrape_category_filter(driver, live_server):
    rows = scrape_products(driver, live_server, category="home")
    assert [r["name"] for r in rows] == [p["name"] for p in PRODUCTS if p["category"] == "home"]


def test_csv_round_trip():
    rows = [{"sku": "P-1", "name": "A, B", "category": "x", "price": 1.5}]
    parsed = list(csv.DictReader(io.StringIO(to_csv(rows))))
    assert parsed == [{"sku": "P-1", "name": "A, B", "category": "x", "price": "1.50"}]


def test_json_round_trip():
    rows = [{"sku": "P-1", "name": "A", "category": "x", "price": 1.5}]
    assert json.loads(to_json(rows)) == rows
