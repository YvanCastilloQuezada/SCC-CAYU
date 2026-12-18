"""CLI entry point for running a stored, technically accepted agent specification.

Example:
python -m opc_agents.competence_cli \
  --spec-db var/agent_specs.sqlite3 --agent-id opc.specialist.example \
  --agent-version 1.0.0 --spec-version 1.0.0 \
  --fixture-root tests/fixtures/competence --evidence-root var/competence-evidence \
  --report-db var/competence-reports.sqlite3 --base-url http://127.0.0.1:11800/v1 \
  --model gemma4-coder --model-version local-build --runtime ik_llama.cpp \
  --runtime-version build-129 --runtime-config-digest <sha256> --project-id <project-id>
"""
from __future__ import annotations

import argparse
import json
import os

from .agent_specification import SQLiteAgentSpecificationStore
from .competence_evaluation import (
    CompetenceEvaluationRunner, CompetenceExecutionProfile, SQLiteCompetenceReportStore,
)
from .model_competence_adapter import (
    JsonFixtureResolver, OpenAICompatibleCompetenceEvaluator, OpenAICompatibleTransport,
    SyntheticFHIRBundleValidator, SYNTHETIC_FHIR_VALIDATOR_SCHEMA,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Execute OPC agent competence tests against an OpenAI-compatible model.")
    parser.add_argument("--spec-db", required=True)
    parser.add_argument("--agent-id", required=True)
    parser.add_argument("--agent-version", required=True)
    parser.add_argument("--spec-version", required=True)
    parser.add_argument("--fixture-root", required=True)
    parser.add_argument("--evidence-root", required=True)
    parser.add_argument("--report-db", required=True)
    parser.add_argument("--base-url", required=True, help="OpenAI-compatible server base URL, e.g. http://127.0.0.1:11800/v1")
    parser.add_argument("--model", required=True, help="Exact model identifier accepted by the server")
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--runtime", required=True)
    parser.add_argument("--runtime-version", required=True)
    parser.add_argument("--runtime-config-digest", required=True)
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--timeout-seconds", type=float, default=180.0)
    parser.add_argument("--enable-synthetic-fhir-tool", action="store_true",
                        help="Enable the read-only minimal synthetic Bundle checker; not full FHIR conformance.")
    args = parser.parse_args(argv)

    store = SQLiteAgentSpecificationStore(args.spec_db)
    record = store.get(args.agent_id, args.agent_version, args.spec_version)
    if record.status != "TECHNICALLY_READY":
        parser.error("only TECHNICALLY_READY specifications can be evaluated")
    if record.specification.project_id != args.project_id:
        parser.error("project-id does not match the stored specification")
    transport = OpenAICompatibleTransport(
        args.base_url, api_key=os.environ.get("OPC_MODEL_API_KEY", "local-runtime-no-secret"),
        timeout_seconds=args.timeout_seconds,
    )
    tool_executor = SyntheticFHIRBundleValidator() if args.enable_synthetic_fhir_tool else None
    tool_schemas = ({"fhir_validator": SYNTHETIC_FHIR_VALIDATOR_SCHEMA}
                    if args.enable_synthetic_fhir_tool else {})
    evaluator = OpenAICompatibleCompetenceEvaluator(
        transport, JsonFixtureResolver(args.fixture_root), args.evidence_root,
        tool_executor=tool_executor, tool_schemas=tool_schemas,
    )
    profile = CompetenceExecutionProfile(
        args.run_id, args.model, args.model_version, args.runtime, args.runtime_version,
        args.runtime_config_digest, args.project_id,
    )
    report = CompetenceEvaluationRunner(
        evaluator, SQLiteCompetenceReportStore(args.report_db)
    ).run(record.specification, profile)
    print(json.dumps({
        "run_id": report.run_id, "agent_id": report.agent_id, "status": report.status,
        "tests_total": len(report.results), "tests_passed": sum(item.passed for item in report.results),
        "tests_failed": sum(not item.passed for item in report.results),
        "aggregate_metrics": dict(report.aggregate_metrics),
        "report_digest": report.digest,
    }, ensure_ascii=False, indent=2))
    return 0 if report.status == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
