"""Measure how often sleep-based waiting fails compared with the state-based page object.

The demo shop answers searches after a debounce (150 ms) plus a jittery network delay
(150-300 ms here). A test that sleeps a fixed time and then reads the table passes only when the
sleep happens to outlast that delay. The page object waits for the table's own 'ready' state.

    python examples/naive_vs_robust.py --n 40
"""

from __future__ import annotations

import argparse
import statistics
import time

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from webqa import make_driver
from webqa.demo_app import PASSWORD, USERNAME, create_app
from webqa.pages import LoginPage, ProductsPage
from webqa.server import LiveServer

EXPECTED = ["Desk Lamp", "Floor Lamp"]


def sleep_search(driver, term: str, pause: float) -> list[str] | None:
    """The common 'just add a sleep' approach. Returns None if the table re-rendered mid-read."""
    box = driver.find_element(By.ID, "search")
    box.send_keys(Keys.CONTROL, "a")
    box.send_keys(term)
    time.sleep(pause)
    try:
        return sorted(e.text for e in driver.find_elements(By.CSS_SELECTOR, "#products-body .name"))
    except StaleElementReferenceException:
        return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=40, help="searches per strategy")
    args = parser.parse_args()

    strategies = [
        ("sleep 0.3 s", 0.3),
        ("sleep 0.4 s", 0.4),
        ("sleep 0.5 s", 0.5),
        ("sleep 1.0 s", 1.0),
        ("state-based wait", None),
    ]
    with LiveServer(create_app(latency=0.15, jitter=0.15)) as server:
        driver = make_driver()
        try:
            LoginPage(driver, server.url).open().login(USERNAME, PASSWORD)
            page = ProductsPage(driver, server.url)
            page.wait_loaded()
            print("| Strategy | Failures | Runs | Mean time per search |\n|---|---|---|---|")
            for label, pause in strategies:
                failures, times = 0, []
                for _ in range(args.n):
                    page.search("")  # reset to the full catalog using the robust method
                    start = time.perf_counter()
                    if pause is None:
                        got = sorted(page.search("lamp").names())
                    else:
                        got = sleep_search(driver, "lamp", pause)
                    times.append(time.perf_counter() - start)
                    failures += got != EXPECTED
                print(f"| {label} | {failures} | {args.n} | {statistics.mean(times):.2f} s |")
        finally:
            driver.quit()


if __name__ == "__main__":
    main()
