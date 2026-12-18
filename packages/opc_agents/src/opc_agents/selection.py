"""Deterministic keyword routing baseline for domain specialists."""
import re
import unicodedata

from .registry import AgentRegistry


def normalize(value):
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", value).strip()


def select_specialists(text, registry=None, max_specialists=6):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be non-empty")
    if max_specialists < 0:
        raise ValueError("max_specialists must be >= 0")
    registry = registry or AgentRegistry()
    haystack = normalize(text)
    matches = []
    for agent_id, words in registry.specialist_keywords.items():
        count = sum(1 for word in words if normalize(word) in haystack)
        if count:
            matches.append((agent_id, count))
    matches.sort(key=lambda item: (-item[1], item[0]))
    return [agent_id for agent_id, _ in matches[:max_specialists]]
