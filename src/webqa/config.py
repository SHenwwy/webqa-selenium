"""Runtime settings, overridable from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass, replace


def _flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    chrome_binary: str | None = None  # WEBQA_CHROME_BINARY
    chromedriver: str | None = None  # WEBQA_CHROMEDRIVER (omit to let Selenium Manager resolve it)
    headless: bool = True  # WEBQA_HEADLESS
    no_sandbox: bool = False  # WEBQA_NO_SANDBOX (defaults to on when running as root, e.g. in containers)
    timeout: float = 10.0  # WEBQA_TIMEOUT, seconds for explicit waits
    artifacts_dir: str = "artifacts"  # WEBQA_ARTIFACTS
    window: tuple[int, int] = (1280, 900)

    @classmethod
    def from_env(cls, **overrides: object) -> Settings:
        is_root = hasattr(os, "geteuid") and os.geteuid() == 0
        base = cls(
            chrome_binary=os.environ.get("WEBQA_CHROME_BINARY") or None,
            chromedriver=os.environ.get("WEBQA_CHROMEDRIVER") or None,
            headless=_flag("WEBQA_HEADLESS", True),
            no_sandbox=_flag("WEBQA_NO_SANDBOX", is_root),
            timeout=float(os.environ.get("WEBQA_TIMEOUT", "10")),
            artifacts_dir=os.environ.get("WEBQA_ARTIFACTS", "artifacts"),
        )
        return replace(base, **overrides)  # type: ignore[arg-type]
