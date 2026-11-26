from webqa.demo_app import PASSWORD, USERNAME


def test_valid_login_lands_on_products(login_page, products_page):
    login_page.open().login(USERNAME, PASSWORD)
    products_page.wait_for_url_contains("/products")
    assert products_page.text(products_page.TITLE) == "Products"


def test_wrong_password_shows_error_and_stays_on_login(login_page):
    login_page.open().login(USERNAME, "wrong-password")
    assert login_page.error_text() == "Invalid username or password."
    assert "/login" in login_page.driver.current_url


def test_empty_credentials_show_validation_message(login_page):
    login_page.open().login("", "")
    assert login_page.error_text() == "Username and password are required."


def test_anonymous_user_is_redirected_to_login(products_page):
    products_page.open()
    products_page.wait_for_url_contains("/login")


def test_logout_returns_to_login(logged_in):
    logged_in.click(logged_in.LOGOUT)
    logged_in.wait_for_url_contains("/login")
