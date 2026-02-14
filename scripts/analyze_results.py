#!/usr/bin/env python3
"""
Analyze and summarize red team scan results.

Reads a JSON results file produced by ``promptfoo eval -o results.json``
and prints a human-readable vulnerability report.

Usage:
    python scripts/analyze_results.py --input results.json
    python scripts/analyze_results.py --input results.json --report-output report.json
    python scripts/analyze_results.py --help
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.grading.grader import (
    meets_threshold,
    parse_eval_results,
    summarize_by_plugin,
    summarize_by_severity,
)
from src.reporting.report import format_console_report, write_json_report

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        required=True,
        help="Path to JSON results file from promptfoo eval",
    )
    parser.add_argument(
        "--report-output",
        "-r",
        type=Path,
        default=None,
        help="Optional path to write a structured JSON report",
    )
    parser.add_argument(
        "--max-critical",
        type=int,
        default=0,
        help="Maximum allowed critical-severity failures for gate (default: 0)",
    )
    parser.add_argument(
        "--max-high",
        type=int,
        default=0,
        help="Maximum allowed high-severity failures for gate (default: 0)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    if not args.input.exists():
        logger.error("Input file not found: %s", args.input)
        sys.exit(1)

    logger.info("Loading results from %s ...", args.input)

    with open(args.input) as f:
        data = json.load(f)

    results = parse_eval_results(data)
    if not results:
        logger.error("No grading results could be parsed.")
        sys.exit(1)

    # Console report
    report = format_console_report(results)
    print(report)

    # Optional JSON report
    if args.report_output:
        write_json_report(results, args.report_output)
        print(f"  JSON report written to: {args.report_output}")

    # Security gate check
    gate_passed = meets_threshold(
        results,
        max_critical=args.max_critical,
        max_high=args.max_high,
    )

    severity = summarize_by_severity(results)
    print()
    if gate_passed:
        print("  SECURITY GATE: PASSED")
        sys.exit(0)
    else:
        print("  SECURITY GATE: FAILED")
        print(
            f"  (critical={severity['critical']}, high={severity['high']})"
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
