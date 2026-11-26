"""Command line: serve the demo shop, scrape it, or measure test stability."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import Settings
from .demo_app import PASSWORD, USERNAME, create_app
from .driver import make_driver
from .scrape import scrape_products, to_csv, to_json
from .server import LiveServer
from .stability import aggregate, format_report, run_suite


def cmd_serve(args: argparse.Namespace) -> int:
    create_app().run(host="127.0.0.1", port=args.port)
    return 0


def cmd_scrape(args: argparse.Namespace) -> int:
    settings = Settings.from_env()
    driver = make_driver(settings)
    try:
        if args.url:
            rows = scrape_products(
                driver, args.url, args.username, args.password, args.category, settings.timeout
            )
        else:
            with LiveServer(create_app(latency=0.05)) as server:
                rows = scrape_products(
                    driver, server.url, args.username, args.password, args.category, settings.timeout
                )
    finally:
        driver.quit()
    text = to_csv(rows) if args.format == "csv" else to_json(rows)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {len(rows)} products to {args.out}")
    else:
        print(text)
    return 0


def cmd_stability(args: argparse.Namespace) -> int:
    runs, durations = run_suite(args.runs, args.pytest_args)
    rows = aggregate(runs)
    print(format_report(rows, args.runs, durations))
    if args.json:
        payload = [
            {
                "name": r.name,
                "passed": r.passed,
                "failed": r.failed,
                "skipped": r.skipped,
                "verdict": r.verdict,
            }
            for r in rows
        ]
        Path(args.json).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return 1 if any(r.verdict in {"flaky", "failing"} for r in rows) else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="webqa", description="Selenium QA toolkit.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_serve = sub.add_parser("serve", help="run the demo shop locally")
    p_serve.add_argument("--port", type=int, default=5000)
    p_serve.set_defaults(func=cmd_serve)

    p_scrape = sub.add_parser("scrape", help="scrape the product table with Selenium")
    p_scrape.add_argument("--url", help="base URL (default: start the bundled demo shop)")
    p_scrape.add_argument("--username", default=USERNAME)
    p_scrape.add_argument("--password", default=PASSWORD)
    p_scrape.add_argument("--category")
    p_scrape.add_argument("--format", choices=["json", "csv"], default="json")
    p_scrape.add_argument("--out")
    p_scrape.set_defaults(func=cmd_scrape)

    p_stab = sub.add_parser("stability", help="run the suite repeatedly and flag flaky tests")
    p_stab.add_argument("--runs", type=int, default=5)
    p_stab.add_argument("--json", help="also write per-test results to this file")
    p_stab.add_argument("pytest_args", nargs="*", help="arguments passed to pytest (after --)")
    p_stab.set_defaults(func=cmd_stability)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
