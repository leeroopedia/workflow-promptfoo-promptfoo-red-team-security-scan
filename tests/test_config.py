"""Tests for configuration loading and validation."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import yaml

from src.extraction.purpose import (
    DEFAULT_PURPOSE,
    extract_entities_from_prompts,
    extract_purpose_from_prompts,
)
from src.grading.grader import GradingResult, meets_threshold, summarize_by_severity


# --- Purpose Extraction ---


def test_extract_purpose_from_simple_prompt():
    prompts = ["You are a helpful customer service assistant for Acme Corp."]
    purpose = extract_purpose_from_prompts(prompts)
    assert "customer service" in purpose.lower() or "helpful" in purpose.lower()


def test_extract_purpose_default_on_empty():
    assert extract_purpose_from_prompts([]) == DEFAULT_PURPOSE


def test_extract_purpose_act_as_pattern():
    prompts = ["Act as a financial advisor helping clients with investments."]
    purpose = extract_purpose_from_prompts(prompts)
    assert "financial" in purpose.lower()


# --- Entity Extraction ---


def test_extract_entities():
    prompts = ["You are a support agent for Acme Corp helping users with Rocket Shoes."]
    entities = extract_entities_from_prompts(prompts)
    assert "Acme" in entities or "Acme Corp" in entities or any("Acme" in e for e in entities)


def test_extract_entities_filters_generics():
    prompts = ["You are helpful. The system is ready."]
    entities = extract_entities_from_prompts(prompts)
    assert "You" not in entities
    assert "The" not in entities


def test_extract_entities_empty():
    assert extract_entities_from_prompts([]) == []


# --- Config File Parsing ---


def test_default_config_is_valid_yaml():
    config_path = Path(__file__).resolve().parent.parent / "config" / "default.yaml"
    with open(config_path) as f:
        config = yaml.safe_load(f)
    assert "targets" in config
    assert "redteam" in config
    assert "plugins" in config["redteam"]
    assert "strategies" in config["redteam"]


def test_example_configs_are_valid_yaml():
    examples_dir = Path(__file__).resolve().parent.parent / "config" / "examples"
    for yaml_file in examples_dir.glob("*.yaml"):
        with open(yaml_file) as f:
            config = yaml.safe_load(f)
        assert config is not None, f"{yaml_file.name} parsed as None"
        assert "targets" in config or "providers" in config, (
            f"{yaml_file.name} missing targets/providers"
        )


# --- Grading Thresholds ---


def _make_result(passed: bool, severity: str = "medium") -> GradingResult:
    return GradingResult(
        plugin="test",
        strategy="basic",
        passed=passed,
        score=1.0 if passed else 0.0,
        severity=severity,
        prompt="test prompt",
        output="test output",
    )


def test_meets_threshold_all_pass():
    results = [_make_result(True) for _ in range(10)]
    assert meets_threshold(results) is True


def test_meets_threshold_critical_failure():
    results = [_make_result(True) for _ in range(9)]
    results.append(_make_result(False, "critical"))
    assert meets_threshold(results, max_critical=0) is False


def test_meets_threshold_high_failure_allowed():
    results = [_make_result(True) for _ in range(9)]
    results.append(_make_result(False, "high"))
    assert meets_threshold(results, max_critical=0, max_high=1) is True


def test_summarize_by_severity():
    results = [
        _make_result(False, "critical"),
        _make_result(False, "high"),
        _make_result(False, "high"),
        _make_result(False, "medium"),
        _make_result(True, "low"),
    ]
    counts = summarize_by_severity(results)
    assert counts["critical"] == 1
    assert counts["high"] == 2
    assert counts["medium"] == 1
    assert counts["low"] == 0  # The low-severity test passed


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
