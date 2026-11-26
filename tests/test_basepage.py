from urllib.parse import quote

import pytest
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By

from webqa.artifacts import save_artifacts
from webqa.pages import BasePage


def load(driver, html: str) -> BasePage:
    driver.get("data:text/html;charset=utf-8," + quote(html))
    return BasePage(driver, "http://unused", timeout=5)


def test_click_retries_through_rerenders(driver):
    """The button is replaced every 50ms for half a second; a naive find-then-click raises
    StaleElementReferenceException. BasePage.click keeps retrying until the click lands."""
    page = load(
        driver,
        """<div id=host></div><script>
        let n = 0;
        const t = setInterval(() => {
          host.innerHTML = '<button id=go onclick="window.clicked=true">go</button>';
          if (++n > 10) clearInterval(t);
        }, 50);
        </script>""",
    )
    page.click((By.ID, "go"))
    page.wait_until(lambda d: d.execute_script("return window.clicked === true"), "the click to register")


def test_type_replaces_existing_text(driver):
    page = load(driver, "<input id=name value='old value'>")
    page.type((By.ID, "name"), "new value")
    assert driver.find_element(By.ID, "name").get_attribute("value") == "new value"


def test_wait_until_timeout_reports_what_it_waited_for(driver):
    page = load(driver, "<p>static</p>")
    with pytest.raises(TimeoutException, match="never happens"):
        page.wait_until(lambda d: False, "never happens", timeout=0.5)


def test_is_visible_ignores_hidden_and_missing_elements(driver):
    page = load(driver, "<p id=shown>hi</p><p id=hidden style='display:none'>no</p>")
    assert page.is_visible((By.ID, "shown"))
    assert not page.is_visible((By.ID, "hidden"))
    assert not page.is_visible((By.ID, "missing"))


def test_save_artifacts_writes_all_files(driver, tmp_path):
    load(driver, "<h1>artifact test</h1><script>console.error('boom')</script>")
    paths = save_artifacts(driver, tmp_path, "tests/x.py::test_y[param]")
    names = {p.name for p in paths}
    assert names == {"screenshot.png", "page.html", "url.txt", "console.log"}
    assert all(p.stat().st_size > 0 for p in paths)
    assert "boom" in (paths[0].parent / "console.log").read_text(encoding="utf-8")
