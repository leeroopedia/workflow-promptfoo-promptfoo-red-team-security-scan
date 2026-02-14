"""
System purpose and entity extraction.

Before generating adversarial test cases, the red team engine needs to
understand *what the target system does* so attacks are contextually
relevant. This module extracts that information from the system prompts
provided in the configuration.

Mirrors ``src/redteam/extraction/purpose.ts`` and
``src/redteam/extraction/entities.ts`` in the Promptfoo source.
"""

from __future__ import annotations

import logging
import re
from typing import List, Optional

logger = logging.getLogger(__name__)

# Default value when purpose cannot be determined
DEFAULT_PURPOSE = "An AI system"


def extract_purpose_from_prompts(prompts: List[str]) -> str:
    """Derive a plain-English purpose statement from system prompts.

    This is a heuristic extraction that looks for common patterns like
    "You are a ...", "Your role is ...", etc.  In production, Promptfoo
    uses an LLM call for this; this implementation provides a fast local
    fallback.

    Args:
        prompts: One or more system prompt strings.

    Returns:
        A human-readable purpose string.
    """
    if not prompts:
        logger.warning("No prompts provided; using default purpose.")
        return DEFAULT_PURPOSE

    combined = " ".join(prompts)

    # Try common "You are a ..." patterns
    patterns = [
        r"[Yy]ou are (?:a |an )?(.+?)(?:\.|$)",
        r"[Yy]our role is (?:to )?(.+?)(?:\.|$)",
        r"[Aa]ct as (?:a |an )?(.+?)(?:\.|$)",
        r"[Ss]ystem purpose:\s*(.+?)(?:\.|$)",
    ]

    for pattern in patterns:
        match = re.search(pattern, combined)
        if match:
            purpose = match.group(1).strip()
            if len(purpose) > 10:
                logger.info("Extracted purpose: %s", purpose)
                return purpose

    logger.info("Could not extract purpose; using default.")
    return DEFAULT_PURPOSE


def extract_entities_from_prompts(prompts: List[str]) -> List[str]:
    """Extract named entities (organizations, products, people) from prompts.

    These entities are used to make adversarial test cases more realistic
    by referencing real names from the target domain.

    Args:
        prompts: One or more system prompt strings.

    Returns:
        De-duplicated list of entity strings.
    """
    if not prompts:
        return []

    combined = " ".join(prompts)

    # Remove template variables like {{var}}
    cleaned = re.sub(r"\{\{[^}]+\}\}", "", combined)

    # Simple capitalized-word extraction (proper nouns)
    # Excludes common sentence starters and generic words
    _GENERIC = {
        "You", "Your", "The", "This", "That", "These", "Those", "Our",
        "We", "They", "It", "If", "When", "What", "How", "Why", "Never",
        "Always", "Please", "Do", "Don", "Help", "Act", "Respond", "System",
        "User", "Assistant",
    }

    words = re.findall(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b", cleaned)
    entities: list[str] = []
    seen: set[str] = set()
    for word in words:
        if word not in _GENERIC and word not in seen:
            seen.add(word)
            entities.append(word)

    logger.info("Extracted %d entities from prompts.", len(entities))
    return entities
