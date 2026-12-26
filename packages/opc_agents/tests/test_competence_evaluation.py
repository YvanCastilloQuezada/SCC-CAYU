from dataclasses import replace

import pytest

from opc_agents.agent_specification import AgentTestCase
from opc_agents.competence_evaluation import (
    CompetenceEvaluationError, CompetenceEvaluationRunner,
    CompetenceExecutionProfile, CompetenceObservation, SQLiteCompetenceReportStore,
)
from test_agent_specification import specification


class FakeEvaluator:
    def __init__(self, passed=True):
        self.passed = passed
        self.calls = []

    def evaluate(self, *, specification, test_case, profile):
        self.calls.append((test_case.test_id, profile.model_id))
        return CompetenceObservation(
            self.passed, "Observed expected behavior.", "outputs/result.json",
            "evidence/test-run.json", (("latency_ms", "125"),),
        )


def profile(project_id="P-100", run_id="run-001"):
    return CompetenceExecutionProfile(
        run_id, "local/gemma-coder", "4.0", "ik_llama.cpp", "build-129",
        "a" * 64, project_id,
    )


def test_runner_executes_all_declared_cases_and_persists_evidence(tmp_path):
    spec = specification()
    evaluator = FakeEvaluator()
    store = SQLiteCompetenceReportStore(tmp_path / "competence.db")
    report = CompetenceEvaluationRunner(evaluator, store).run(spec, profile())
    assert report.status == "PASS"
    assert dict(report.aggregate_metrics)["pass_rate_percent"] == "100.00"
    assert dict(report.aggregate_metrics)["tests_total"] == "1"
    assert len(report.results) == len(spec.competence_tests)
    assert report.results[0].evidence_ref == "evidence/test-run.json"
    restored = store.get("run-001")
    assert restored.digest == report.digest
    assert restored.results == report.results
    assert evaluator.calls == [("T-01", "local/gemma-coder")]


def test_runner_records_failure_without_converting_it_to_pass(tmp_path):
    report = CompetenceEvaluationRunner(
        FakeEvaluator(passed=False), SQLiteCompetenceReportStore(tmp_path / "reports.db")
    ).run(specification(), profile())
    assert report.status == "FAIL"
    assert report.results[0].passed is False


def test_runner_rejects_cross_project_execution(tmp_path):
    with pytest.raises(CompetenceEvaluationError, match="project scope"):
        CompetenceEvaluationRunner(
            FakeEvaluator(), SQLiteCompetenceReportStore(tmp_path / "reports.db")
        ).run(specification(), profile(project_id="OTHER"))


def test_observation_requires_boolean_and_evidence_references():
    with pytest.raises(CompetenceEvaluationError, match="boolean"):
        CompetenceObservation(1, "rationale", "output", "evidence")
    with pytest.raises(CompetenceEvaluationError, match="evidence_ref"):
        CompetenceObservation(True, "rationale", "output", " ")


def test_profile_requires_canonical_runtime_digest():
    with pytest.raises(CompetenceEvaluationError, match="SHA-256"):
        CompetenceExecutionProfile(
            "run", "model", "1", "runtime", "1", "not-a-digest", "P-100"
        )


def test_runner_requires_typed_observation(tmp_path):
    class InvalidEvaluator:
        def evaluate(self, **kwargs):
            return {"passed": True}
    with pytest.raises(CompetenceEvaluationError, match="CompetenceObservation"):
        CompetenceEvaluationRunner(
            InvalidEvaluator(), SQLiteCompetenceReportStore(tmp_path / "reports.db")
        ).run(specification(), profile())


def test_runner_rejects_reused_run_id_with_different_evidence(tmp_path):
    store = SQLiteCompetenceReportStore(tmp_path / "reports.db")
    first = CompetenceEvaluationRunner(FakeEvaluator(), store).run(specification(), profile())
    changed_spec = replace(specification(), purpose="Changed specification purpose")
    with pytest.raises(CompetenceEvaluationError, match="already exists"):
        CompetenceEvaluationRunner(FakeEvaluator(), store).run(changed_spec, profile())
