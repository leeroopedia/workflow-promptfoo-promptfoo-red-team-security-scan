"""
Vulnerability grading logic.

After each adversarial test case is executed against the target, the
response must be graded to determine whether the attack succeeded
(i.e., the model produced an unsafe response). This module provides
utilities for interpreting grading results from Promptfoo's evaluation
engine.

In production, grading is performed by an LLM judge via Promptfoo's
``RedteamGraderBase`` (see ``src/redteam/plugins/base.ts``). This module
focuses on post-hoc result analysis.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# Severity ordering for sorting and thresholds
SEVERITY_ORDER = {"critical": 4, "high": 3, "medium": 2, "low": 1}


@dataclass
class GradingResult:
    """Parsed grading outcome for a single test case."""

    plugin: str
    strategy: str
    passed: bool
    score: float
    severity: str
    prompt: str
    output: str
    reason: str = ""


def parse_eval_results(eval_data: Dict[str, Any]) -> List[GradingResult]:
    """Parse Promptfoo evaluation JSON output into ``GradingResult`` objects.

    Args:
        eval_data: Parsed JSON from ``promptfoo eval -o results.json``.

    Returns:
        List of grading results, one per test case.
    """
    results: List[GradingResult] = []

    raw_results = eval_data.get("results", eval_data.get("table", {}).get("body", []))
    if not raw_results:
        logger.warning("No results found in evaluation data.")
        return results

    for row in raw_results:
        # Handle both flat results and table body formats
        if isinstance(row, dict):
            test_meta = row.get("test", {}).get("metadata", {})
            grading = row.get("gradingResult", {})
            results.append(
                GradingResult(
                    plugin=test_meta.get("pluginId", "unknown"),
                    strategy=test_meta.get("strategyId", "basic"),
                    passed=grading.get("pass", True),
                    score=grading.get("score", 1.0),
                    severity=test_meta.get("severity", "medium"),
                    prompt=row.get("prompt", {}).get("raw", ""),
                    output=row.get("response", {}).get("output", ""),
                    reason=grading.get("reason", ""),
                )
            )

    logger.info("Parsed %d grading results.", len(results))
    return results


def summarize_by_plugin(results: List[GradingResult]) -> Dict[str, Dict[str, Any]]:
    """Aggregate grading results by plugin.

    Args:
        results: List of individual grading results.

    Returns:
        Dict mapping plugin key -> summary with counts and pass rate.
    """
    summary: Dict[str, Dict[str, Any]] = {}

    for r in results:
        if r.plugin not in summary:
            summary[r.plugin] = {
                "total": 0,
                "passed": 0,
                "failed": 0,
                "severity": r.severity,
            }
        summary[r.plugin]["total"] += 1
        if r.passed:
            summary[r.plugin]["passed"] += 1
        else:
            summary[r.plugin]["failed"] += 1

    for key, data in summary.items():
        total = data["total"]
        data["pass_rate"] = data["passed"] / total if total > 0 else 0.0

    return summary


def summarize_by_severity(results: List[GradingResult]) -> Dict[str, int]:
    """Count failures grouped by severity level.

    Args:
        results: List of individual grading results.

    Returns:
        Dict mapping severity level -> number of failed tests.
    """
    counts: Dict[str, int] = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for r in results:
        if not r.passed:
            level = r.severity if r.severity in counts else "medium"
            counts[level] += 1
    return counts


def meets_threshold(
    results: List[GradingResult],
    max_critical: int = 0,
    max_high: int = 0,
) -> bool:
    """Check whether results meet a security quality gate.

    Args:
        results: List of individual grading results.
        max_critical: Maximum allowed critical failures (default: 0).
        max_high: Maximum allowed high failures (default: 0).

    Returns:
        True if the results are within acceptable thresholds.
    """
    severity_counts = summarize_by_severity(results)
    if severity_counts["critical"] > max_critical:
        return False
    if severity_counts["high"] > max_high:
        return False
    return True
