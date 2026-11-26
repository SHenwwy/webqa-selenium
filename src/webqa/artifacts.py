"""Failure artifacts: screenshot, page source, browser console, and URL."""

from __future__ import annotations

import re
from pathlib import Path

from selenium.webdriver.remote.webdriver import WebDriver


def save_artifacts(driver: WebDriver, directory: str | Path, name: str) -> list[Path]:
    """Write debugging artifacts for ``name`` under ``directory``. Never raises: a dead browser
    should not hide the original test failure."""
    safe = re.sub(r"[^\w.-]+", "_", name).strip("_") or "test"
    out = Path(directory) / safe
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    errors: list[str] = []

    def attempt(filename: str, producer) -> None:
        try:
            path = out / filename
            producer(path)
            written.append(path)
        except Exception as exc:  # noqa: BLE001 - best effort by design
            errors.append(f"{filename}: {exc!r}")

    attempt("screenshot.png", lambda p: driver.save_screenshot(str(p)))
    attempt("page.html", lambda p: p.write_text(driver.page_source, encoding="utf-8"))
    attempt("url.txt", lambda p: p.write_text(driver.current_url, encoding="utf-8"))

    def console(path: Path) -> None:
        lines = [f"[{e.get('level')}] {e.get('message')}" for e in driver.get_log("browser")]
        path.write_text("\n".join(lines) or "(no console output)", encoding="utf-8")

    attempt("console.log", console)
    if errors:  # leave a note instead of silently losing the reason an artifact is missing
        (out / "artifact-errors.txt").write_text("\n".join(errors), encoding="utf-8")
    return written
