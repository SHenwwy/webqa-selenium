"""Flaky-test detection: run a suite N times and compare outcomes per test.

A test that both passes and fails across identical runs is flaky: the result depends on timing,
not on the code. Reports per-test pass counts so flakes can be fixed or quarantined.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


def parse_junit(path: str | Path) -> dict[str, str]:
    """Map ``classname::name`` to 'passed', 'failed' or 'skipped' for one JUnit XML file."""
    outcomes: dict[str, str] = {}
    for case in ET.parse(path).iter("testcase"):
        name = f"{case.get('classname', '')}::{case.get('name', '')}"
        if case.find("failure") is not None or case.find("error") is not None:
            outcomes[name] = "failed"
        elif case.find("skipped") is not None:
            outcomes[name] = "skipped"
        else:
            outcomes[name] = "passed"
    return outcomes


@dataclass(frozen=True)
class StabilityRow:
    name: str
    passed: int
    failed: int
    skipped: int

    @property
    def verdict(self) -> str:
        if self.passed and self.failed:
            return "flaky"
        if self.failed:
            return "failing"
        if self.passed:
            return "passing"
        return "skipped"


_ORDER = {"flaky": 0, "failing": 1, "passing": 2, "skipped": 3}


def aggregate(runs: list[dict[str, str]]) -> list[StabilityRow]:
    names = sorted({name for run in runs for name in run})
    rows = []
    for name in names:
        outcomes = [run[name] for run in runs if name in run]
        rows.append(
            StabilityRow(
                name,
                outcomes.count("passed"),
                outcomes.count("failed"),
                outcomes.count("skipped"),
            )
        )
    return sorted(rows, key=lambda r: (_ORDER[r.verdict], r.name))


def run_suite(
    runs: int, pytest_args: list[str], cwd: str | Path | None = None
) -> tuple[list[dict[str, str]], list[float]]:
    """Run pytest ``runs`` times in subprocesses; return per-run outcomes and wall-clock seconds."""
    results: list[dict[str, str]] = []
    durations: list[float] = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(runs):
            xml = Path(tmp) / f"run{i}.xml"
            cmd = [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                f"--junitxml={xml}",
                *pytest_args,
            ]
            start = time.perf_counter()
            subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
            durations.append(time.perf_counter() - start)
            results.append(parse_junit(xml) if xml.exists() else {})
    return results, durations


def format_report(rows: list[StabilityRow], runs: int, durations: list[float]) -> str:
    flaky = [r for r in rows if r.verdict == "flaky"]
    failing = [r for r in rows if r.verdict == "failing"]
    mean = sum(durations) / len(durations) if durations else 0.0
    summary = (
        f"{runs} runs, {len(rows)} tests, {len(flaky)} flaky, {len(failing)} consistently failing "
        f"(mean run time {mean:.1f}s)"
    )
    lines = [summary]
    problem = flaky + failing
    if not problem:
        lines.append("No flaky tests detected.")
        return "\n".join(lines)
    lines += ["", "| Test | Passed | Failed | Verdict |", "|---|---|---|---|"]
    lines += [f"| {r.name} | {r.passed} | {r.failed} | {r.verdict} |" for r in problem]
    return "\n".join(lines)
