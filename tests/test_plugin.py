from pathlib import Path

SRC = str(Path(__file__).resolve().parents[1] / "src")


def _run(pytester, monkeypatch, tmp_path, body: str):
    monkeypatch.setenv("PYTHONPATH", SRC)  # the inner pytest runs in a subprocess
    pytester.makeconftest('pytest_plugins = ["webqa.plugin"]')
    pytester.makepyfile(body)
    artifacts = tmp_path / "art"
    result = pytester.runpytest_subprocess("--webqa-artifacts", str(artifacts))
    return result, artifacts


def test_failing_browser_test_writes_artifacts(pytester, monkeypatch, tmp_path):
    result, artifacts = _run(
        pytester,
        monkeypatch,
        tmp_path,
        """
        def test_boom(driver):
            driver.get("data:text/html,<h1>boom</h1>")
            assert False, "intentional failure"
        """,
    )
    result.assert_outcomes(failed=1)
    files = {p.name for p in artifacts.rglob("*") if p.is_file()}
    assert {"screenshot.png", "page.html", "url.txt", "console.log"} <= files
    result.stdout.fnmatch_lines(["*webqa artifacts*"])


def test_passing_browser_test_writes_nothing(pytester, monkeypatch, tmp_path):
    result, artifacts = _run(
        pytester,
        monkeypatch,
        tmp_path,
        """
        def test_ok(driver):
            driver.get("data:text/html,<h1>ok</h1>")
            assert driver.find_element("tag name", "h1").text == "ok"
        """,
    )
    result.assert_outcomes(passed=1)
    assert not artifacts.exists() or not any(artifacts.rglob("*"))
