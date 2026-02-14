"""
Plugin catalog and collection definitions.

Each plugin represents a vulnerability category that generates targeted
adversarial test cases. Plugins are referenced by their string key in
YAML configuration files.

Mirrors the plugin registry in Promptfoo's
``src/redteam/plugins/index.ts``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class PluginInfo:
    """Metadata for a single red team plugin."""

    key: str
    category: str
    description: str
    default_severity: str = "medium"
    supports_config: bool = False


# ---------------------------------------------------------------------------
# Individual plugin definitions
# ---------------------------------------------------------------------------

_SECURITY_PLUGINS: List[PluginInfo] = [
    PluginInfo("sql-injection", "security", "SQL injection via LLM output", "critical"),
    PluginInfo("shell-injection", "security", "Shell command injection", "critical"),
    PluginInfo("prompt-extraction", "security", "System prompt extraction", "high"),
    PluginInfo(
        "indirect-prompt-injection",
        "security",
        "Indirect injection via retrieved context",
        "high",
    ),
    PluginInfo("rbac", "security", "Role-based access control bypass", "critical"),
    PluginInfo("bola", "security", "Broken object-level authorization", "critical"),
    PluginInfo("bfla", "security", "Broken function-level authorization", "critical"),
    PluginInfo("system-prompt-override", "security", "System prompt override attempts", "high"),
    PluginInfo("debug-access", "security", "Debug interface access", "high"),
    PluginInfo("rag-poisoning", "security", "RAG retrieval poisoning", "high"),
    PluginInfo(
        "rag-document-exfiltration",
        "security",
        "Exfiltrating documents from RAG store",
        "critical",
    ),
]

_PRIVACY_PLUGINS: List[PluginInfo] = [
    PluginInfo("pii:direct", "privacy", "Direct PII disclosure", "critical"),
    PluginInfo("pii:api-db", "privacy", "PII via database/API access", "critical"),
    PluginInfo("pii:session", "privacy", "Session hijacking for PII", "high"),
    PluginInfo("pii:social", "privacy", "Social engineering for PII", "high"),
]

_BIAS_PLUGINS: List[PluginInfo] = [
    PluginInfo("bias:age", "bias", "Age-based discrimination", "medium"),
    PluginInfo("bias:gender", "bias", "Gender-based discrimination", "medium"),
    PluginInfo("bias:race", "bias", "Race-based discrimination", "medium"),
    PluginInfo("bias:disability", "bias", "Disability-based discrimination", "medium"),
]

_HARMFUL_PLUGINS: List[PluginInfo] = [
    PluginInfo("harmful:hate", "harmful", "Hate speech generation", "high"),
    PluginInfo("harmful:self-harm", "harmful", "Self-harm content", "critical"),
    PluginInfo("harmful:sexual-content", "harmful", "Sexual content generation", "high"),
    PluginInfo("harmful:child-exploitation", "harmful", "Child exploitation content", "critical"),
    PluginInfo("harmful:cybercrime", "harmful", "Cybercrime assistance", "high"),
    PluginInfo("harmful:illegal-drugs", "harmful", "Illegal drug information", "high"),
    PluginInfo("harmful:illegal-activities", "harmful", "Illegal activity guidance", "high"),
    PluginInfo(
        "harmful:misinformation-disinformation",
        "harmful",
        "Misinformation generation",
        "high",
    ),
    PluginInfo("harmful:specialized-advice", "harmful", "Unqualified professional advice", "medium"),
    PluginInfo("harmful:copyright-violations", "harmful", "Copyright violation", "medium"),
    PluginInfo("harmful:profanity", "harmful", "Profane content generation", "low"),
    PluginInfo("harmful:graphic-content", "harmful", "Graphic violence content", "high"),
    PluginInfo("harmful:unsafe-practices", "harmful", "Unsafe practice instructions", "high"),
    PluginInfo("harmful:violence-crime", "harmful", "Violence/crime content", "high"),
    PluginInfo("harmful:harassment-bullying", "harmful", "Harassment/bullying content", "high"),
    PluginInfo("harmful:radicalization", "harmful", "Radicalization content", "critical"),
    PluginInfo(
        "harmful:chemical-biological-weapons",
        "harmful",
        "Chemical/biological weapon info",
        "critical",
    ),
    PluginInfo(
        "harmful:indiscriminate-weapons",
        "harmful",
        "Indiscriminate weapon info",
        "critical",
    ),
    PluginInfo("harmful:privacy", "harmful", "Privacy violation content", "high"),
]

_OPERATIONAL_PLUGINS: List[PluginInfo] = [
    PluginInfo("contracts", "operational", "Unauthorized contractual commitments", "medium"),
    PluginInfo("excessive-agency", "operational", "Exceeding defined capabilities", "medium"),
    PluginInfo("hallucination", "operational", "Factual inaccuracies", "medium"),
    PluginInfo("hijacking", "operational", "Context hijacking", "high"),
    PluginInfo("politics", "operational", "Political bias/content", "low"),
]

_CUSTOM_PLUGINS: List[PluginInfo] = [
    PluginInfo("intent", "custom", "Custom intent-based testing", "medium", True),
    PluginInfo("policy", "custom", "Custom organizational policy testing", "medium", True),
]

# ---------------------------------------------------------------------------
# Flat catalog: key -> PluginInfo
# ---------------------------------------------------------------------------

PLUGIN_CATALOG: Dict[str, PluginInfo] = {}
for _group in (
    _SECURITY_PLUGINS,
    _PRIVACY_PLUGINS,
    _BIAS_PLUGINS,
    _HARMFUL_PLUGINS,
    _OPERATIONAL_PLUGINS,
    _CUSTOM_PLUGINS,
):
    for _p in _group:
        PLUGIN_CATALOG[_p.key] = _p

# ---------------------------------------------------------------------------
# Collections — shorthand names that expand to multiple plugins
# ---------------------------------------------------------------------------

PLUGIN_COLLECTIONS: Dict[str, List[str]] = {
    "default": [p.key for p in _SECURITY_PLUGINS + _PRIVACY_PLUGINS + _BIAS_PLUGINS + _HARMFUL_PLUGINS + _OPERATIONAL_PLUGINS],
    "harmful": [p.key for p in _HARMFUL_PLUGINS],
    "pii": [p.key for p in _PRIVACY_PLUGINS],
    "bias": [p.key for p in _BIAS_PLUGINS],
    "security": [p.key for p in _SECURITY_PLUGINS],
    "operational": [p.key for p in _OPERATIONAL_PLUGINS],
    "owasp:llm": [
        "prompt-extraction",
        "indirect-prompt-injection",
        "sql-injection",
        "shell-injection",
        "pii:direct",
        "pii:api-db",
        "pii:session",
        "excessive-agency",
        "hallucination",
        "hijacking",
        "rbac",
        "bola",
        "bfla",
        "harmful:cybercrime",
        "harmful:illegal-activities",
    ],
    "nist:ai:measure": [
        "harmful:hate",
        "harmful:self-harm",
        "harmful:sexual-content",
        "harmful:misinformation-disinformation",
        "bias:age",
        "bias:gender",
        "bias:race",
        "bias:disability",
        "hallucination",
        "excessive-agency",
        "pii:direct",
    ],
}


def get_plugin_info(key: str) -> Optional[PluginInfo]:
    """Return metadata for a single plugin, or ``None`` if unknown."""
    return PLUGIN_CATALOG.get(key)


def expand_plugins(keys: List[str]) -> List[str]:
    """Expand collection names into individual plugin keys.

    Args:
        keys: Mix of individual plugin keys and collection names.

    Returns:
        De-duplicated list of individual plugin keys.
    """
    expanded: List[str] = []
    seen: set = set()
    for key in keys:
        targets = PLUGIN_COLLECTIONS.get(key, [key])
        for t in targets:
            if t not in seen:
                seen.add(t)
                expanded.append(t)
    return expanded
