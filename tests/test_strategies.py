"""Tests for the strategy registry."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.strategies.registry import (
    DEFAULT_STRATEGIES,
    STRATEGY_CATALOG,
    expand_strategies,
    get_strategy_info,
)


def test_catalog_not_empty():
    assert len(STRATEGY_CATALOG) > 0, "Strategy catalog should not be empty"


def test_all_strategies_have_required_fields():
    for key, info in STRATEGY_CATALOG.items():
        assert info.key == key
        assert info.category
        assert info.description


def test_get_strategy_info_known():
    info = get_strategy_info("jailbreak:meta")
    assert info is not None
    assert info.category == "jailbreak"


def test_get_strategy_info_unknown():
    info = get_strategy_info("nonexistent-strategy-xyz")
    assert info is None


def test_default_strategies_exist_in_catalog():
    for key in DEFAULT_STRATEGIES:
        assert key in STRATEGY_CATALOG, f"Default strategy '{key}' not in catalog"


def test_expand_strategies_individual():
    result = expand_strategies(["base64", "rot13"])
    assert result == ["base64", "rot13"]


def test_expand_strategies_collection():
    result = expand_strategies(["other-encodings"])
    assert "camelcase" in result
    assert "morse" in result
    assert "piglatin" in result
    assert "emoji" in result


def test_multi_turn_flag():
    crescendo = get_strategy_info("crescendo")
    assert crescendo is not None
    assert crescendo.is_multi_turn is True

    base64 = get_strategy_info("base64")
    assert base64 is not None
    assert base64.is_multi_turn is False


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
