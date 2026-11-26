import pytest

from webqa.demo_app import PASSWORD, USERNAME, create_app
from webqa.pages import CartPage, LoginPage, ProductsPage
from webqa.server import LiveServer

pytest_plugins = ["webqa.plugin", "pytester"]


@pytest.fixture(scope="session")
def live_server():
    """The demo shop on a free port, shared by every test in this worker."""
    with LiveServer(create_app(latency=0.1)) as server:
        yield server.url


@pytest.fixture
def login_page(driver, live_server, webqa_settings):
    return LoginPage(driver, live_server, webqa_settings.timeout)


@pytest.fixture
def products_page(driver, live_server, webqa_settings):
    return ProductsPage(driver, live_server, webqa_settings.timeout)


@pytest.fixture
def cart_page(driver, live_server, webqa_settings):
    return CartPage(driver, live_server, webqa_settings.timeout)


@pytest.fixture
def logged_in(login_page, products_page):
    """A browser already signed in and sitting on a fully loaded product table."""
    login_page.open().login(USERNAME, PASSWORD)
    return products_page.wait_loaded()
