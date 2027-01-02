"""Validated W3C trace-context handling at SCC HTTP boundaries.

Trace context is correlation metadata only. It never authenticates a caller,
grants permissions, or changes an SCC authorization decision.
"""
from __future__ import annotations

import re

_TRACEPARENT = re.compile(
    r"^(?P<version>[0-9a-f]{2})-(?P<trace_id>[0-9a-f]{32})-"
    r"(?P<span_id>[0-9a-f]{16})-(?P<flags>[0-9a-f]{2})$"
)


def validated_traceparent(value: object) -> str | None:
    """Return a canonical W3C traceparent, or None for absent/invalid input."""
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    match = _TRACEPARENT.fullmatch(candidate)
    if match is None:
        return None
    version = match.group("version")
    trace_id = match.group("trace_id")
    span_id = match.group("span_id")
    if version == "ff" or trace_id == "0" * 32 or span_id == "0" * 16:
        return None
    # Version 00 has exactly the four fields matched above. Future versions
    # may append fields; preserve only the known base form until supported.
    if version != "00":
        return None
    return candidate


def traceparent_from_wsgi(environ: dict[str, object]) -> str | None:
    """Extract only the W3C traceparent header from a WSGI environment."""
    return validated_traceparent(environ.get("HTTP_TRACEPARENT"))
