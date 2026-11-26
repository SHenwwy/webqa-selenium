"""Reusable pytest plugin: a ``driver`` fixture and automatic artifacts on failure.

Enable it from a root conftest.py::

    pytest_plugins = ["webqa.plugin"]
"""

from __future__ import annotations

import pytest

from .artifacts import save_artifacts
from .config import Settings
from .driver import make_driver


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("webqa")
    group.addoption("--webqa-artifacts", default=None, help="directory for failure artifacts")
    group.addoption("--webqa-headed", action="store_true", help="show the browser window")


@pytest.fixture(scope="session")
def webqa_settings(request: pytest.FixtureRequest) -> Settings:
    overrides: dict[str, object] = {}
    if request.config.getoption("--webqa-artifacts"):
        overrides["artifacts_dir"] = request.config.getoption("--webqa-artifacts")
    if request.config.getoption("--webqa-headed"):
        overrides["headless"] = False
    return Settings.from_env(**overrides)


@pytest.fixture
def driver(webqa_settings: Settings):
    """A fresh browser per test, so tests cannot leak cookies or state into each other."""
    instance = make_driver(webqa_settings)
    yield instance
    instance.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    funcargs = getattr(item, "funcargs", {})
    browser = funcargs.get("driver")
    if browser is None:
        return
    settings = funcargs.get("webqa_settings") or Settings.from_env()
    paths = save_artifacts(browser, settings.artifacts_dir, item.nodeid)
    if paths:
        report.sections.append(("webqa artifacts", str(paths[0].parent)))
