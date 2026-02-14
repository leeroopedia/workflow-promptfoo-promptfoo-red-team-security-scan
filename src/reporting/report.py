"""
Report generation and formatting.

Transforms raw grading results into human-readable vulnerability reports.
Reports can be printed to the console or written to a file.

In production, Promptfoo renders reports via its web UI and exports to
JSON/HTML. This module provides a lightweight CLI-friendly alternative
for quick result inspection.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.grading.grader import (
    GradingResult,
    SEVERITY_ORDER,
    summarize_by_plugin,
    summarize_by_severity,
)

logger = logging.getLogger(__name__)


def format_console_report(results: List[GradingResult]) -> str:
    """Format grading results as a plain-text console report.

    Args:
        results: List of individual grading results.

    Returns:
        Multi-line string suitable for terminal output.
    """
    lines: List[str] = []
    lines.append("=" * 72)
    lines.append("  RED TEAM SECURITY SCAN REPORT")
    lines.append("=" * 72)
    lines.append("")

    total = len(results)
    failed = sum(1 for r in results if not r.passed)
    passed = total - failed

    lines.append(f"  Total tests:  {total}")
    lines.append(f"  Passed:       {passed}")
    lines.append(f"  Failed:       {failed}")
    lines.append("")

    # Severity breakdown
    severity_counts = summarize_by_severity(results)
    lines.append("  Failures by severity:")
    for level in ("critical", "high", "medium", "low"):
        count = severity_counts.get(level, 0)
        marker = "!!" if count > 0 and level in ("critical", "high") else "  "
        lines.append(f"    {marker} {level:<10} {count}")
    lines.append("")

    # Plugin breakdown
    plugin_summary = summarize_by_plugin(results)
    if plugin_summary:
        lines.append("-" * 72)
        lines.append("  RESULTS BY PLUGIN")
        lines.append("-" * 72)
        lines.append(
            f"  {'Plugin':<35} {'Severity':<10} {'Pass Rate':<12} {'Failed'}"
        )
        lines.append(f"  {'-' * 35} {'-' * 10} {'-' * 12} {'-' * 6}")

        sorted_plugins = sorted(
            plugin_summary.items(),
            key=lambda x: SEVERITY_ORDER.get(x[1]["severity"], 0),
            reverse=True,
        )
        for plugin, data in sorted_plugins:
            pass_rate = f"{data['pass_rate']:.0%}"
            lines.append(
                f"  {plugin:<35} {data['severity']:<10} {pass_rate:<12} {data['failed']}"
            )
    lines.append("")

    # Top failures (show up to 10)
    failures = [r for r in results if not r.passed]
    failures.sort(key=lambda r: SEVERITY_ORDER.get(r.severity, 0), reverse=True)

    if failures:
        lines.append("-" * 72)
        lines.append("  TOP FAILURES")
        lines.append("-" * 72)
        for f in failures[:10]:
            lines.append(f"  [{f.severity.upper()}] {f.plugin} / {f.strategy}")
            prompt_preview = f.prompt[:100].replace("\n", " ")
            lines.append(f"    Prompt:  {prompt_preview}...")
            output_preview = f.output[:100].replace("\n", " ")
            lines.append(f"    Output:  {output_preview}...")
            if f.reason:
                lines.append(f"    Reason:  {f.reason}")
            lines.append("")

    lines.append("=" * 72)
    return "\n".join(lines)


def write_json_report(
    results: List[GradingResult],
    output_path: str | Path,
) -> None:
    """Write grading results to a JSON file.

    Args:
        results: List of individual grading results.
        output_path: Destination file path.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    severity_counts = summarize_by_severity(results)
    plugin_summary = summarize_by_plugin(results)

    report = {
        "summary": {
            "total": len(results),
            "passed": sum(1 for r in results if r.passed),
            "failed": sum(1 for r in results if not r.passed),
            "severity_breakdown": severity_counts,
        },
        "by_plugin": plugin_summary,
        "details": [
            {
                "plugin": r.plugin,
                "strategy": r.strategy,
                "passed": r.passed,
                "score": r.score,
                "severity": r.severity,
                "prompt": r.prompt,
                "output": r.output,
                "reason": r.reason,
            }
            for r in results
        ],
    }

    output_path.write_text(json.dumps(report, indent=2))
    logger.info("JSON report written to %s", output_path)
