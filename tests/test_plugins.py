"""Tests for the plugin registry."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.plugins.registry import (
    PLUGIN_CATALOG,
    PLUGIN_COLLECTIONS,
    expand_plugins,
    get_plugin_info,
)


def test_catalog_not_empty():
    assert len(PLUGIN_CATALOG) > 0, "Plugin catalog should not be empty"


def test_all_plugins_have_required_fields():
    for key, info in PLUGIN_CATALOG.items():
        assert info.key == key
        assert info.category in ("security", "privacy", "bias", "harmful", "operational", "custom")
        assert info.description
        assert info.default_severity in ("low", "medium", "high", "critical")


def test_get_plugin_info_known():
    info = get_plugin_info("sql-injection")
    assert info is not None
    assert info.category == "security"
    assert info.default_severity == "critical"


def test_get_plugin_info_unknown():
    info = get_plugin_info("nonexistent-plugin-xyz")
    assert info is None


def test_expand_plugins_individual():
    result = expand_plugins(["sql-injection", "pii:direct"])
    assert result == ["sql-injection", "pii:direct"]


def test_expand_plugins_collection():
    result = expand_plugins(["pii"])
    assert "pii:direct" in result
    assert "pii:api-db" in result
    assert "pii:session" in result
    assert "pii:social" in result


def test_expand_plugins_deduplication():
    result = expand_plugins(["pii:direct", "pii"])
    assert result.count("pii:direct") == 1


def test_collections_exist():
    assert "default" in PLUGIN_COLLECTIONS
    assert "harmful" in PLUGIN_COLLECTIONS
    assert "owasp:llm" in PLUGIN_COLLECTIONS


def test_collection_plugins_are_in_catalog():
    for collection_name, keys in PLUGIN_COLLECTIONS.items():
        for key in keys:
            assert key in PLUGIN_CATALOG, (
                f"Plugin '{key}' in collection '{collection_name}' not in catalog"
            )


if __name__ == "__main__":
    import pytest

    pytest.main([__file__, "-v"])
