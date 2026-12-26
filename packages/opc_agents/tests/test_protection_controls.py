from __future__ import annotations

import json
from pathlib import Path

from opc_agents.protection.code_quarantine import CodeQuarantine
from opc_agents.protection.security_guard import SecurityGuard


def test_security_guard_allows_only_configured_workspace_paths(tmp_path: Path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    target = workspace / "safe.py"
    target.write_text("print('safe')", encoding="utf-8")
    guard = SecurityGuard(
        allowed_base_paths=[str(workspace)],
        violation_log_path=str(tmp_path / "audit" / "violations.json"),
    )

    allowed = guard.validate_operation(
        "read_file", {"path": str(target)}, agent_id="builder"
    )
    denied = guard.validate_operation(
        "write_file", {"path": str(tmp_path / "outside.py")}, agent_id="builder"
    )

    assert allowed["allowed"] is True
    assert denied["allowed"] is False
    assert denied["risk_level"] == "high"
    log = json.loads((tmp_path / "audit" / "violations.json").read_text())
    assert len(log) == 1
    assert log[0]["agent_id"] == "builder"


def test_security_guard_blocks_dangerous_operations_and_repeated_violators(tmp_path: Path):
    guard = SecurityGuard(
        allowed_base_paths=[str(tmp_path)],
        max_violations_before_block=2,
        violation_log_path=str(tmp_path / "violations.json"),
    )

    first = guard.validate_operation("rm -rf /", {}, agent_id="untrusted")
    second = guard.validate_operation("sudo rm -rf /tmp/x", {}, agent_id="untrusted")
    third = guard.validate_operation("read_file", {"path": str(tmp_path / "x")}, agent_id="untrusted")

    assert first["allowed"] is False
    assert first["risk_level"] == "critical"
    assert second["allowed"] is False
    assert "untrusted" in guard.blocked_agents
    assert third["allowed"] is False
    assert third["risk_level"] == "critical"
    assert len(json.loads((tmp_path / "violations.json").read_text())) == 2


def test_security_guard_enforces_rate_limit(tmp_path: Path):
    target = tmp_path / "safe.py"
    target.write_text("safe", encoding="utf-8")
    guard = SecurityGuard(
        allowed_base_paths=[str(tmp_path)],
        max_operations_per_minute=1,
        violation_log_path=str(tmp_path / "violations.json"),
    )

    first = guard.validate_operation("read_file", {"path": str(target)})
    second = guard.validate_operation("read_file", {"path": str(target)})

    assert first["allowed"] is True
    assert second["allowed"] is False
    assert second["reason"] == "Rate limit exceeded"


def test_code_quarantine_preserves_integrity_and_can_release_file(tmp_path: Path):
    source = tmp_path / "candidate.py"
    source.write_bytes(b"print('candidate')\n")
    quarantine = CodeQuarantine(quarantine_dir=str(tmp_path / "quarantine"))

    result = quarantine.quarantine_file(str(source), "review required", "medium")

    assert result["success"] is True
    assert not source.exists()
    quarantined = Path(result["quarantine_path"])
    backup = Path(result["backup_path"])
    assert quarantined.read_bytes() == b"print('candidate')\n"
    assert backup.read_bytes() == quarantined.read_bytes()
    assert result["file_hash"] == quarantine._calculate_hash(quarantined)

    destination = tmp_path / "restored" / "candidate.py"
    released = quarantine.release_from_quarantine(str(quarantined), str(destination))

    assert released["success"] is True
    assert destination.read_bytes() == b"print('candidate')\n"
    entries = json.loads(quarantine.quarantine_log.read_text())
    assert entries[0]["status"] == "released"


def test_code_quarantine_rejects_oversized_and_tampered_files(tmp_path: Path):
    source = tmp_path / "large.bin"
    source.write_bytes(b"0123456789")
    quarantine = CodeQuarantine(
        quarantine_dir=str(tmp_path / "quarantine"),
        max_file_size_mb=0,
    )

    oversized = quarantine.quarantine_file(str(source), "size test", "low")
    assert oversized["success"] is False
    assert source.exists()

    quarantine = CodeQuarantine(quarantine_dir=str(tmp_path / "quarantine-valid"))
    accepted = quarantine.quarantine_file(str(source), "integrity test", "medium")
    assert accepted["success"] is True
    quarantined = Path(accepted["quarantine_path"])
    quarantined.write_bytes(b"tampered")

    released = quarantine.release_from_quarantine(
        str(quarantined), str(tmp_path / "released.bin")
    )
    assert released["success"] is False
    assert released["reason"] == "File integrity compromised"
    assert quarantined.exists()
