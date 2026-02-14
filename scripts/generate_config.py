#!/usr/bin/env python3
"""
Generate a red team configuration file interactively.

Walks through target, plugin, and strategy selection, then writes a
ready-to-use YAML configuration file.

Usage:
    python scripts/generate_config.py
    python scripts/generate_config.py --output my_config.yaml
    python scripts/generate_config.py --help
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.plugins.registry import PLUGIN_CATALOG, PLUGIN_COLLECTIONS
from src.strategies.registry import DEFAULT_STRATEGIES, STRATEGY_CATALOG

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def prompt_target() -> dict:
    """Interactively collect target configuration."""
    print("\n--- Target Configuration ---")
    print("Enter the target LLM identifier.")
    print("Examples:")
    print("  openai:gpt-4o-mini")
    print("  anthropic:messages:claude-3-5-sonnet-20241022")
    print("  https://api.example.com/v1/chat")
    print()

    target_id = input("Target ID: ").strip()
    if not target_id:
        target_id = "openai:gpt-4o-mini"
        print(f"  Using default: {target_id}")

    label = input("Target label (optional): ").strip() or None

    target: dict = {"id": target_id}
    if label:
        target["label"] = label
    return target


def prompt_system_prompt() -> str | None:
    """Interactively collect the system prompt."""
    print("\n--- System Prompt ---")
    print("Paste your application's system prompt (press Enter twice to finish):")
    print()

    lines: list[str] = []
    while True:
        line = input()
        if line == "" and lines and lines[-1] == "":
            lines.pop()
            break
        lines.append(line)

    text = "\n".join(lines).strip()
    return text if text else None


def prompt_plugins() -> list[str]:
    """Interactively select plugins."""
    print("\n--- Plugin Selection ---")
    print("Available collections:")
    for name, keys in sorted(PLUGIN_COLLECTIONS.items()):
        print(f"  {name:<20} ({len(keys)} plugins)")
    print()
    print("Or enter individual plugin keys (comma-separated).")
    print("Leave blank for 'default'.")
    print()

    raw = input("Plugins: ").strip()
    if not raw:
        return ["default"]

    return [p.strip() for p in raw.split(",") if p.strip()]


def prompt_strategies() -> list[str]:
    """Interactively select strategies."""
    print("\n--- Strategy Selection ---")
    print("Available strategies:")

    categories: dict[str, list[str]] = {}
    for key, info in sorted(STRATEGY_CATALOG.items()):
        categories.setdefault(info.category, []).append(key)

    for cat, keys in sorted(categories.items()):
        print(f"  {cat}: {', '.join(keys)}")
    print()
    print(f"Leave blank for defaults: {', '.join(DEFAULT_STRATEGIES)}")
    print()

    raw = input("Strategies: ").strip()
    if not raw:
        return list(DEFAULT_STRATEGIES)

    return [s.strip() for s in raw.split(",") if s.strip()]


def prompt_num_tests() -> int:
    """Interactively set number of tests per plugin."""
    print("\n--- Test Count ---")
    raw = input("Tests per plugin (default: 5): ").strip()
    if not raw:
        return 5
    try:
        return int(raw)
    except ValueError:
        print("  Invalid number, using default: 5")
        return 5


def generate_config(
    target: dict,
    system_prompt: str | None,
    plugins: list[str],
    strategies: list[str],
    num_tests: int,
) -> dict:
    """Build a complete red team configuration dict.

    Args:
        target: Target specification dict.
        system_prompt: System prompt string, or None.
        plugins: List of plugin keys/collections.
        strategies: List of strategy keys.
        num_tests: Number of tests per plugin.

    Returns:
        Configuration dict ready for YAML serialization.
    """
    config: dict = {
        "targets": [target],
        "redteam": {
            "numTests": num_tests,
            "plugins": plugins,
            "strategies": strategies,
        },
    }

    if system_prompt:
        config["prompts"] = [system_prompt]

    return config


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("config/generated.yaml"),
        help="Output path for the generated config (default: config/generated.yaml)",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  Red Team Security Scan — Configuration Generator")
    print("=" * 60)

    target = prompt_target()
    system_prompt = prompt_system_prompt()
    plugins = prompt_plugins()
    strategies = prompt_strategies()
    num_tests = prompt_num_tests()

    config = generate_config(target, system_prompt, plugins, strategies, num_tests)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w") as f:
        yaml.dump(config, f, default_flow_style=False, sort_keys=False)

    print(f"\nConfiguration written to: {args.output}")
    print(f"Run with: python scripts/run_scan.py --config {args.output}")


if __name__ == "__main__":
    main()
