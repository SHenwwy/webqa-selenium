import pytest

from webqa.demo_app import BY_SKU


def test_add_to_cart_updates_badge(logged_in):
    assert logged_in.cart_count() == 0
    assert logged_in.add_to_cart("P-100") == 1


def test_adding_same_item_twice_increments_quantity(logged_in, cart_page):
    logged_in.add_to_cart("P-100")
    logged_in.add_to_cart("P-100")
    cart_page.open()
    assert cart_page.lines() == [{"sku": "P-100", "name": "Desk Lamp", "qty": 2, "line_total": 49.80}]


def test_cart_total_matches_selected_items(logged_in, cart_page):
    skus = ["P-100", "P-201", "P-303"]
    for sku in skus:
        logged_in.add_to_cart(sku)
    cart_page.open()
    assert cart_page.total() == pytest.approx(sum(BY_SKU[s]["price"] for s in skus))
    assert [line["sku"] for line in cart_page.lines()] == skus


def test_remove_line_updates_total(logged_in, cart_page):
    logged_in.add_to_cart("P-100")
    logged_in.add_to_cart("P-201")
    cart_page.open()
    cart_page.remove("P-100")
    assert [line["sku"] for line in cart_page.lines()] == ["P-201"]
    assert cart_page.total() == pytest.approx(BY_SKU["P-201"]["price"])


def test_cart_persists_across_reload(logged_in, driver):
    logged_in.add_to_cart("P-100")
    driver.refresh()
    logged_in.wait_loaded()
    assert logged_in.cart_count() == 1


def test_new_session_has_empty_cart(logged_in, cart_page):
    cart_page.open()
    assert cart_page.is_empty()
