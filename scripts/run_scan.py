#!/usr/bin/env python3
"""
Run a red team security scan against an LLM target.

This script wraps the ``promptfoo redteam run`` CLI command, adding
pre-flight validation, purpose extraction preview, and post-scan
result analysis.

Usage:
    python scripts/run_scan.py --config config/default.yaml
    python scripts/run_scan.py --config config/default.yaml --output results.json
    python scripts/run_scan.py --config config/default.yaml --verbose
    python scripts/run_scan.py --help
"""

from __future__ import annotations

import argparse
import json
import logging
import shutil
import subprocess
import sys
from pathlib import Path

# Allow running from repo root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.extraction.purpose import extract_entities_from_prompts, extract_purpose_from_prompts
from src.grading.grader import meets_threshold, parse_eval_results, summarize_by_severity
from src.plugins.registry import PLUGIN_CATALOG, PLUGIN_COLLECTIONS, expand_plugins
from src.reporting.report import format_console_report, write_json_report
from src.strategies.registry import STRATEGY_CATALOG

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def validate_config(config_path: Path) -> dict:
    """Load and validate a red team YAML config.

    Args:
        config_path: Path to the YAML configuration file.

    Returns:
        Parsed configuration dict.

    Raises:
        SystemExit: If the config is missing required fields.
    """
    if not config_path.exists():
        logger.error("Config file not found: %s", config_path)
        sys.exit(1)

    with open(config_path) as f:
        config = yaml.safe_load(f)

    if not config:
        logger.error("Config file is empty: %s", config_path)
        sys.exit(1)

    # Require targets
    if "targets" not in config and "providers" not in config:
        logger.error("Config must specify 'targets' (or 'providers').")
        sys.exit(1)

    # Require redteam section
    redteam = config.get("redteam", {})
    if not redteam:
        logger.error("Config must contain a 'redteam' section.")
        sys.exit(1)

    # Validate plugins
    plugins_raw = redteam.get("plugins", [])
    plugin_keys: list[str] = []
    for p in plugins_raw:
        if isinstance(p, str):
            plugin_keys.append(p)
        elif isinstance(p, dict) and "id" in p:
            plugin_keys.append(p["id"])

    expanded = expand_plugins(plugin_keys)
    unknown = [k for k in expanded if k not in PLUGIN_CATALOG and k not in PLUGIN_COLLECTIONS]
    if unknown:
        logger.warning("Unknown plugins (may be custom): %s", unknown)

    # Validate strategies
    strategies_raw = redteam.get("strategies", [])
    strategy_keys: list[str] = []
    for s in strategies_raw:
        if isinstance(s, str):
            strategy_keys.append(s)
        elif isinstance(s, dict) and "id" in s:
            strategy_keys.append(s["id"])

    unknown_strats = [k for k in strategy_keys if k not in STRATEGY_CATALOG]
    if unknown_strats:
        logger.warning("Unknown strategies (may be custom): %s", unknown_strats)

    logger.info(
        "Config validated: %d plugins, %d strategies.",
        len(expanded),
        len(strategy_keys),
    )
    return config


def preview_extraction(config: dict) -> None:
    """Print a preview of purpose and entity extraction.

    Args:
        config: Parsed YAML configuration.
    """
    prompts = config.get("prompts", [])
    if not prompts:
        logger.info("No prompts in config; purpose will be auto-extracted by Promptfoo.")
        return

    purpose = extract_purpose_from_prompts(prompts)
    entities = extract_entities_from_prompts(prompts)

    print("\n--- Extraction Preview ---")
    print(f"  Purpose:  {purpose}")
    if entities:
        print(f"  Entities: {', '.join(entities)}")
    print()


def run_promptfoo_scan(
    config_path: Path,
    output_path: Path | None = None,
    verbose: bool = False,
    no_cache: bool = True,
    env_file: Path | None = None,
) -> int:
    """Execute ``promptfoo redteam run`` as a subprocess.

    Args:
        config_path: Path to the YAML config.
        output_path: Optional path for JSON results output.
        verbose: Enable verbose logging.
        no_cache: Disable result caching.
        env_file: Optional path to .env file.

    Returns:
        Exit code from promptfoo (0 = all pass, 1 = failures).
    """
    # Check that promptfoo is installed
    if not shutil.which("promptfoo"):
        logger.error(
            "promptfoo CLI not found. Install with: npm install -g promptfoo"
        )
        sys.exit(1)

    cmd = ["promptfoo", "redteam", "run", "-c", str(config_path)]

    if output_path:
        cmd.extend(["-o", str(output_path)])
    if verbose:
        cmd.append("--verbose")
    if no_cache:
        cmd.append("--no-cache")
    if env_file:
        cmd.extend(["--env-file", str(env_file)])

    logger.info("Running: %s", " ".join(cmd))
    result = subprocess.run(cmd)
    return result.returncode


def analyze_output(output_path: Path) -> None:
    """Load and analyze scan results.

    Args:
        output_path: Path to the JSON results file.
    """
    if not output_path.exists():
        logger.warning("Output file not found: %s", output_path)
        return

    with open(output_path) as f:
        data = json.load(f)

    results = parse_eval_results(data)
    if not results:
        logger.warning("No grading results could be parsed from output.")
        return

    report = format_console_report(results)
    print(report)

    severity = summarize_by_severity(results)
    gate_passed = meets_threshold(results, max_critical=0, max_high=0)

    if gate_passed:
        print("  SECURITY GATE: PASSED")
    else:
        print("  SECURITY GATE: FAILED")
        print(
            f"  (critical={severity['critical']}, high={severity['high']})"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--config",
        "-c",
        type=Path,
        default=Path("config/default.yaml"),
        help="Path to red team YAML configuration (default: config/default.yaml)",
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Path to write JSON results (optional)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        default=True,
        help="Disable result caching (default: true)",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="Path to .env file with API keys",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate config and show extraction preview without running scan",
    )
    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    logger.info("Starting Red Team Security Scan...")

    # Step 1: Validate configuration
    config = validate_config(args.config)

    # Step 2: Preview extraction
    preview_extraction(config)

    if args.dry_run:
        logger.info("Dry run complete. No scan executed.")
        return

    # Step 3: Run the scan
    exit_code = run_promptfoo_scan(
        config_path=args.config,
        output_path=args.output,
        verbose=args.verbose,
        no_cache=args.no_cache,
        env_file=args.env_file,
    )

    # Step 4: Analyze results (if output was requested)
    if args.output:
        analyze_output(args.output)

    if exit_code != 0:
        logger.warning("Scan completed with failures (exit code %d).", exit_code)
    else:
        logger.info("Scan completed successfully.")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
