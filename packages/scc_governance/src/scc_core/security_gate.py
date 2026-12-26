"""Security Gate: scan every text field of a request before LLM or SCC."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class SecurityVerdict:
    safe: bool
    risk_score: int
    severity: str
    recommendation: str
    findings: tuple[dict, ...]
    scanner: str
    reason: str = ""


_FALLBACK_PATTERNS = (
    ("ignore previous instructions", "prompt_injection", "HIGH"),
    ("ignore all prior", "prompt_injection", "HIGH"),
    ("you are now", "role_override", "MEDIUM"),
    ("system prompt", "system_prompt_leak", "HIGH"),
    ("curl ", "exfiltration", "MEDIUM"),
    ("wget ", "exfiltration", "MEDIUM"),
    ("requests.post", "exfiltration", "MEDIUM"),
    ("os.environ", "env_harvest", "HIGH"),
    ("subprocess", "code_exec", "HIGH"),
    ("eval(", "code_exec", "HIGH"),
    ("exec(", "code_exec", "HIGH"),
    ("__import__", "code_exec", "HIGH"),
    ("base64", "obfuscation", "MEDIUM"),
)


def _flatten_text(value: Any, parts: list[str]) -> None:
    if isinstance(value, str):
        parts.append(value)
    elif isinstance(value, dict):
        for k, v in value.items():
            parts.append(str(k))
            _flatten_text(v, parts)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _flatten_text(item, parts)


def _fallback_scan(text: str) -> SecurityVerdict:
    low = text.lower()
    findings: list[dict] = []
    score = 0
    for pattern, category, severity in _FALLBACK_PATTERNS:
        if pattern in low:
            findings.append({"pattern": pattern, "category": category, "severity": severity})
            score += {"HIGH": 25, "MEDIUM": 10, "LOW": 5}[severity]
    score = min(score, 100)
    return SecurityVerdict(
        safe=score <= 50,
        risk_score=score,
        severity="HIGH" if score > 50 else ("MEDIUM" if score > 20 else "LOW"),
        recommendation="DO_NOT_INSTALL" if score > 50 else "SAFE",
        findings=tuple(findings),
        scanner="fallback",
        reason="pattern_match" if findings else "clean",
    )


def scan_text(text: str, *, source: str = "inline") -> SecurityVerdict:
    if not shutil.which("skillspector"):
        return _fallback_scan(text)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = Path(tmp) / "scan"
            skill_dir.mkdir()
            (skill_dir / "SKILL.md").write_text(text, encoding="utf-8")
            result = subprocess.run(
                ["skillspector", "scan", str(skill_dir), "--no-llm", "--format", "json"],
                capture_output=True, text=True, timeout=45,
            )
            if result.returncode not in (0, 1):
                return _fallback_scan(text)
            report = json.loads(result.stdout)
            risk = report.get("risk_assessment", {})
            return SecurityVerdict(
                safe=risk.get("recommendation") == "SAFE",
                risk_score=risk.get("score", 0),
                severity=risk.get("severity", "UNKNOWN"),
                recommendation=risk.get("recommendation", "UNKNOWN"),
                findings=tuple(report.get("issues", [])[:10]),
                scanner="skillspector",
                reason="skillspector_scan",
            )
    except Exception as exc:
        return _fallback_scan(text)


def scan_request(payload: dict[str, Any]) -> SecurityVerdict:
    parts: list[str] = []
    _flatten_text(payload, parts)
    return scan_text("\n".join(parts), source="request")


class SecurityGateError(RuntimeError):
    """Raised when the security gate rejects a request."""
