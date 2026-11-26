# webqa-selenium

[![CI](https://github.com/SHenwwy/webqa-selenium/actions/workflows/ci.yml/badge.svg)](https://github.com/SHenwwy/webqa-selenium/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![selenium](https://img.shields.io/badge/selenium-4-43B02A)
![license](https://img.shields.io/badge/license-MIT-green)

A Selenium test framework built around the problems that make browser tests unreliable: pages that re-render, responses that arrive late, and failures you can't reproduce. It covers the three things Selenium is used for: **end-to-end testing**, **UI testing**, and **web scraping**.

- **Page objects with timing built in.** `BasePage` retries through stale elements and intercepted clicks, and every wait reports what it was waiting for.
- **A reusable pytest plugin.** A fresh browser per test, and on failure it saves a screenshot, the page HTML, the URL and the browser console log.
- **A flaky-test detector.** `webqa stability` runs your suite N times and reports tests that both pass and fail.
- **A Selenium scraper** that reads a dynamically loaded table without racing the page.
- **A local demo shop** as the system under test, so the whole suite runs offline with no external sites.

## Measured results

All numbers come from real Chrome 153 runs in a 2-core container.

**Suite:** 35 tests (login, search and filter, sort, cart, page-object behaviour, plugin, scraper, flake detector).

| Run | Time |
|---|---|
| `pytest` (serial) | 46 s |
| `pytest -n 4` (pytest-xdist) | 24 s |

**Stability:** `webqa stability --runs 5 -- tests -n 4` executed the suite 5 times (175 test executions): **0 flaky, 0 consistently failing.**

**Sleeps versus state-based waits.** `examples/naive_vs_robust.py` searches the demo shop 100 times per strategy. The shop debounces input (150 ms) and answers after 150-300 ms of jittery latency, like a real network.

| Strategy | Failures | Mean time per search |
|---|---|---|
| `sleep(0.3)` | 100 / 100 | 0.40 s |
| `sleep(0.4)` | 35 / 100 | 0.47 s |
| `sleep(0.5)` | 0 / 100 | 0.56 s |
| `sleep(1.0)` | 0 / 100 | 1.06 s |
| **state-based wait (page object)** | **0 / 100** | **0.57 s** |

The takeaway is not that sleeps always fail. A sleep that happens to exceed the worst-case delay passes, but you only find that value by tuning against one environment, and it fails the moment the network is slower (`0.4 s` fails about a third of the time here). The state-based wait costs the same as the tuned sleep and needs no tuning. This is a single synthetic scenario on one machine, so read it as an illustration of the mechanism, not a benchmark of Selenium in general.

## How the timing problems are handled

- **Synchronous loading state.** The demo app flips `data-state="loading"` the instant a filter changes (before its debounce and fetch), so `wait_loaded()` can never match a stale "ready" from before the change.
- **Stale responses are dropped.** Each change invalidates in-flight requests, so a slow answer to an old query can't overwrite a newer one (there is a test that injects exactly this race).
- **Atomic table reads.** `ProductsPage.rows()` snapshots the table in one script call. Reading cell by cell with `WebElement`s races with re-renders and raises `StaleElementReferenceException`.
- **Retrying actions.** `BasePage.click` and `type` retry through stale, intercepted and not-yet-interactable states until the timeout, with a message naming the locator.

## Usage

```bash
pip install -e ".[dev]"
pytest                      # run the suite (needs Chrome; Selenium Manager fetches the driver)
pytest -n auto              # in parallel
webqa stability --runs 5 -- tests -n auto
webqa scrape --category outdoor --format csv --out products.csv
webqa serve                 # run the demo shop at http://127.0.0.1:5000 (login: demo / secret123)
```

Use the plugin in your own project:

```python
# conftest.py
pytest_plugins = ["webqa.plugin"]


# test_example.py
def test_title(driver):
    driver.get("https://example.com")
    assert (
        "Example" in driver.title
    )  # on failure: artifacts/<test>/{screenshot.png,page.html,url.txt,console.log}
```

Configuration is by environment variable (all optional):

| Variable | Default | Purpose |
|---|---|---|
| `WEBQA_HEADLESS` | `1` | set `0` to watch the browser (or pass `--webqa-headed`) |
| `WEBQA_CHROME_BINARY` | auto | path to the Chrome binary |
| `WEBQA_CHROMEDRIVER` | Selenium Manager | path to a chromedriver matching the browser |
| `WEBQA_NO_SANDBOX` | on when running as root | needed in some containers |
| `WEBQA_TIMEOUT` | `10` | seconds for explicit waits |
| `WEBQA_ARTIFACTS` | `artifacts` | where failure artifacts go (or `--webqa-artifacts`) |

## Limitations

- **Chrome only.** The driver factory targets Chrome. Firefox or Edge would need another branch in `make_driver`.
- **The system under test is a local demo shop**, which keeps the suite hermetic but is not a real site. The page objects show the technique; real sites need their own.
- **Select-all uses Ctrl+A**, which is right on Linux and Windows. On macOS use `Keys.COMMAND`.
- **Scrape only what you are allowed to.** The scraper is pointed at the bundled demo by default; for anything else, respect the site's terms and robots.txt.
- **Timings are from a 2-core container**, so the parallel speedup (1.9x with 4 workers) will differ on other machines.

## Project layout

```
src/webqa/
  config.py       Settings from environment variables
  driver.py       Chrome driver factory
  plugin.py       pytest plugin: driver fixture + failure artifacts
  artifacts.py    screenshot / HTML / URL / console log capture
  pages/          BasePage and the Login, Products and Cart page objects
  demo_app.py     the Flask demo shop (system under test)
  server.py       run the demo app on a background thread
  scrape.py       Selenium scraper with JSON/CSV output
  stability.py    repeat-run flake detection from JUnit XML
  cli.py          the webqa command
examples/naive_vs_robust.py   the sleep-vs-wait measurement above
tests/                        35 tests
```

## License

MIT
