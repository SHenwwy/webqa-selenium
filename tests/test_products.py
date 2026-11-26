import time

from selenium.webdriver.common.keys import Keys

from webqa.demo_app import PRODUCTS


def test_catalog_loads_all_products(logged_in):
    assert len(logged_in.rows()) == len(PRODUCTS)
    assert logged_in.result_count() == len(PRODUCTS)


def test_search_filters_by_name(logged_in):
    logged_in.search("lamp")
    assert sorted(logged_in.names()) == ["Desk Lamp", "Floor Lamp"]
    assert logged_in.result_count() == 2


def test_search_is_case_insensitive(logged_in):
    logged_in.search("LAMP")
    assert sorted(logged_in.names()) == ["Desk Lamp", "Floor Lamp"]


def test_category_filter(logged_in):
    logged_in.filter_category("outdoor")
    rows = logged_in.rows()
    assert len(rows) == 4
    assert {row["category"] for row in rows} == {"outdoor"}


def test_search_and_category_combine(logged_in):
    logged_in.filter_category("office")
    logged_in.search("m")
    expected = sorted(p["name"] for p in PRODUCTS if p["category"] == "office" and "m" in p["name"].lower())
    assert sorted(logged_in.names()) == expected


def test_no_results_shows_empty_state(logged_in):
    logged_in.search("zzz-no-such-product")
    assert logged_in.rows() == []
    assert logged_in.is_visible(logged_in.EMPTY)


def test_clearing_search_restores_catalog(logged_in):
    logged_in.search("lamp")
    logged_in.search("")
    assert logged_in.result_count() == len(PRODUCTS)
    assert not logged_in.is_visible(logged_in.EMPTY)


def test_sort_by_price_ascending_then_descending(logged_in):
    logged_in.toggle_price_sort()
    ascending = [row["price"] for row in logged_in.rows()]
    assert ascending == sorted(ascending)
    logged_in.toggle_price_sort()
    descending = [row["price"] for row in logged_in.rows()]
    assert descending == sorted(descending, reverse=True)


def test_slow_response_for_old_query_does_not_overwrite_new_one(logged_in):
    """Type a query, let its request start, then change it before the first response returns.
    The late response must be ignored, and the table must settle on the newest query."""
    box = logged_in.find(logged_in.SEARCH)
    # Separate calls: within one send_keys call Ctrl stays held, so the text would become shortcuts.
    box.send_keys(Keys.CONTROL, "a")
    box.send_keys("lamp")
    time.sleep(0.2)  # deliberately inject the race: debounce (150ms) fires, response still in flight
    box.send_keys(Keys.CONTROL, "a")
    box.send_keys("chair")
    logged_in.wait_loaded()
    assert logged_in.names() == ["Folding Chair"]
