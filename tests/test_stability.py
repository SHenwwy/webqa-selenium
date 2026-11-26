from webqa.stability import aggregate, format_report, parse_junit, run_suite

JUNIT = """<?xml version="1.0"?>
<testsuites><testsuite name="s" tests="4">
  <testcase classname="t.mod" name="test_pass"/>
  <testcase classname="t.mod" name="test_fail"><failure message="x"/></testcase>
  <testcase classname="t.mod" name="test_error"><error message="x"/></testcase>
  <testcase classname="t.mod" name="test_skip"><skipped/></testcase>
</testsuite></testsuites>"""


def test_parse_junit_maps_outcomes(tmp_path):
    path = tmp_path / "r.xml"
    path.write_text(JUNIT, encoding="utf-8")
    assert parse_junit(path) == {
        "t.mod::test_pass": "passed",
        "t.mod::test_fail": "failed",
        "t.mod::test_error": "failed",
        "t.mod::test_skip": "skipped",
    }


def test_aggregate_classifies_each_test():
    runs = [
        {"a::stable": "passed", "a::flaky": "passed", "a::broken": "failed"},
        {"a::stable": "passed", "a::flaky": "failed", "a::broken": "failed"},
        {"a::stable": "passed", "a::flaky": "passed", "a::broken": "failed"},
    ]
    rows = {r.name: r for r in aggregate(runs)}
    assert rows["a::stable"].verdict == "passing"
    assert rows["a::flaky"].verdict == "flaky" and (rows["a::flaky"].passed, rows["a::flaky"].failed) == (
        2,
        1,
    )
    assert rows["a::broken"].verdict == "failing"
    assert [r.verdict for r in aggregate(runs)][:2] == ["flaky", "failing"]  # problems sort first


def test_report_says_clean_when_nothing_flaky():
    rows = aggregate([{"a::x": "passed"}, {"a::x": "passed"}])
    assert "No flaky tests detected." in format_report(rows, 2, [1.0, 1.0])


def test_run_suite_catches_a_real_flaky_test(tmp_path):
    """End to end: a test that fails only on its first execution must be reported as flaky."""
    (tmp_path / "test_sometimes.py").write_text(
        "from pathlib import Path\n"
        "def test_first_run_fails():\n"
        "    counter = Path(__file__).with_name('count.txt')\n"
        "    n = int(counter.read_text()) + 1 if counter.exists() else 1\n"
        "    counter.write_text(str(n))\n"
        "    assert n != 1\n"
        "def test_always_passes():\n"
        "    assert True\n",
        encoding="utf-8",
    )
    runs, durations = run_suite(3, ["test_sometimes.py"], cwd=tmp_path)
    verdicts = {r.name.split("::")[-1]: r.verdict for r in aggregate(runs)}
    assert verdicts == {"test_first_run_fails": "flaky", "test_always_passes": "passing"}
    assert len(durations) == 3
