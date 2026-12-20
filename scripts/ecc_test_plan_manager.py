#!/usr/bin/env python3
"""Extract model-proposed ECC tests into reviewable SCC authorization requests.

This tool never executes commands, imports ECC, or treats model output as approval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_TEST_TYPES = {
    "static_analysis", "unit_test", "integration_test",
    "performance_test", "security_review", "manual_review",
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def stable_id(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:20]


def load_records(path):
    records = []
    with path.open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {line_number}: {exc}") from exc
            records.append(record)
    return records


def build_proposals(records):
    proposals = []
    for record in records:
        capability = record.get("capability", {})
        capability_id = capability.get("id")
        source_hash = capability.get("source_hash")
        if not capability_id or not source_hash:
            continue
        for evaluation in record.get("evaluations", []):
            if evaluation.get("status") != "completed":
                continue
            assessment = evaluation.get("assessment", {})
            for index, test in enumerate(assessment.get("proposed_tests", [])):
                test_type = test.get("test_type")
                if test_type not in ALLOWED_TEST_TYPES:
                    continue
                identity = "|".join((
                    capability_id, source_hash, evaluation.get("evaluator_id", ""),
                    str(index), json.dumps(test, sort_keys=True, ensure_ascii=False),
                ))
                plan = {
                    "schema_version": 1,
                    "proposal_id": stable_id(identity),
                    "created_at": utc_now(),
                    "status": "pending_scc_review",
                    "decision_authority": "SCC",
                    "origin": {
                        "capability_id": capability_id,
                        "logical_path": capability.get("logical_path"),
                        "category": capability.get("category"),
                        "source_hash": source_hash,
                        "upstream_commit": record.get("upstream_commit"),
                        "evaluator_id": evaluation.get("evaluator_id"),
                        "model": evaluation.get("model_reported") or evaluation.get("configured_model"),
                        "prompt_version": evaluation.get("prompt_version"),
                    },
                    "test_proposal": test,
                    "execution": {
                        "authorized": False,
                        "executed": False,
                        "authorization_id": None,
                        "sandbox_profile": None,
                        "command_allowlist": [],
                        "network": "deny",
                        "credentials": "none",
                        "source_mount": "read_only",
                        "resource_limits": None,
                    },
                    "required_scc_decision": {
                        "decision": "approve_or_reject",
                        "must_bind_to_source_hash": source_hash,
                        "must_define_sandbox_profile": True,
                        "must_define_exact_command_allowlist": True,
                        "must_define_resource_limits": True,
                        "must_have_expiry": True,
                        "must_be_auditable": True,
                    },
                }
                proposals.append(plan)
    return proposals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("var/ecc-evaluation/model-assessments.jsonl"))
    parser.add_argument("--output", type=Path, default=Path("var/ecc-evaluation/test-proposals"))
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    if not args.input.is_file():
        parser.error(f"Assessment file not found: {args.input}")
    proposals = build_proposals(load_records(args.input))
    if args.limit > 0:
        proposals = proposals[:args.limit]
    args.output.mkdir(parents=True, exist_ok=True)
    index_path = args.output / "proposal-index.jsonl"
    with index_path.open("w", encoding="utf-8") as stream:
        for proposal in proposals:
            target = args.output / f"{proposal['proposal_id']}.json"
            target.write_text(json.dumps(proposal, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
            stream.write(json.dumps({
                "proposal_id": proposal["proposal_id"],
                "capability_id": proposal["origin"]["capability_id"],
                "status": proposal["status"],
                "path": target.name,
            }, ensure_ascii=False) + "\\n")
    print(f"Proposals generated: {len(proposals)}")
    print(f"Pending SCC review: {len(proposals)}")
    print("No test was authorized or executed.")


if __name__ == "__main__":
    main()
