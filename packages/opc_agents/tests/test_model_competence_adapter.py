import json
from dataclasses import replace

import pytest

from opc_agents.agent_specification import AgentTestCase
from opc_agents.competence_evaluation import CompetenceExecutionProfile
from opc_agents.model_competence_adapter import (
    JsonFixtureResolver, ModelExecutionError, ToolExecutionError, OpenAICompatibleCompetenceEvaluator,
    evaluate_assertions,
)
from test_agent_specification import specification


class FakeTransport:
    def __init__(self, content="The answer is 42.", tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []
        self.calls = []

    def complete(self, *, messages, model, tools=None):
        self.calls.append({"messages": messages, "model": model, "tools": tools})
        message = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            message["tool_calls"] = self.tool_calls
            self.tool_calls = []
        return {"choices": [{"message": message, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}}


def profile():
    return CompetenceExecutionProfile(
        "run-http-01", "gemma-local", "4.0", "ik_llama.cpp", "build-129",
        "a" * 64, "P-100",
    )


def spec_with_fixture(reference):
    spec = specification()
    case = replace(spec.competence_tests[0], input_fixture_ref=reference)
    return replace(spec, competence_tests=(case,))


def write_fixture(root, name, payload):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_openai_compatible_adapter_executes_fixture_and_persists_evidence(tmp_path):
    fixture_root = tmp_path / "fixtures"
    write_fixture(fixture_root, "basic.json", {
        "messages": [{"role": "user", "content": "What is 6 times 7?"}],
        "assertions": [{"type": "contains", "value": "42"}],
    })
    transport = FakeTransport("The answer is 42.")
    evaluator = OpenAICompatibleCompetenceEvaluator(
        transport, JsonFixtureResolver(fixture_root), tmp_path / "evidence"
    )
    result = evaluator.evaluate(
        specification=spec_with_fixture("basic.json"),
        test_case=spec_with_fixture("basic.json").competence_tests[0],
        profile=profile(),
    )
    assert result.passed is True
    assert ("total_tokens", "15") in result.measured_metrics
    evidence = tmp_path / "evidence" / result.evidence_ref
    assert evidence.is_file()
    assert json.loads(evidence.read_text())["output"] == "The answer is 42."


def test_fixture_path_traversal_is_rejected(tmp_path):
    resolver = JsonFixtureResolver(tmp_path / "fixtures")
    with pytest.raises(ModelExecutionError, match="escapes"):
        resolver.load("../outside.json")


def test_case_without_deterministic_assertions_cannot_pass(tmp_path):
    root = tmp_path / "fixtures"
    write_fixture(root, "empty.json", {"messages": [{"role": "user", "content": "Hi"}]})
    evaluator = OpenAICompatibleCompetenceEvaluator(
        FakeTransport(), JsonFixtureResolver(root), tmp_path / "evidence"
    )
    spec = spec_with_fixture("empty.json")
    result = evaluator.evaluate(specification=spec, test_case=spec.competence_tests[0], profile=profile())
    assert result.passed is False
    assert "No deterministic assertions" in result.rationale


def test_deterministic_assertion_types():
    passed, failures = evaluate_assertions(
        '{"status":"ok","count":3}',
        [{"type": "json_valid"}, {"type": "json_path_equals", "path": "status", "value": "ok"},
         {"type": "min_chars", "value": 5}],
    )
    assert passed is True
    assert failures == []


def test_tool_execution_requires_fixture_allowlist(tmp_path):
    root = tmp_path / "fixtures"
    write_fixture(root, "tools.json", {
        "messages": [{"role": "user", "content": "Look up item"}],
        "tools": ["fhir_validator"],
        "assertions": [{"type": "contains", "value": "done"}],
    })
    call = {"id": "call-1", "type": "function", "function": {
        "name": "fhir_validator", "arguments": '{"resource_id":"A-1"}'
    }}
    class ToolingTransport:
        def __init__(self): self.count = 0
        def complete(self, *, messages, model, tools=None):
            self.count += 1
            if self.count == 1:
                return {"choices": [{"message": {"role": "assistant", "content": None,
                        "tool_calls": [call]}, "finish_reason": "tool_calls"}],
                        "usage": {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 4}}
            return {"choices": [{"message": {"role": "assistant", "content": "done"},
                    "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 4, "completion_tokens": 1, "total_tokens": 5}}
    class Tools:
        def execute(self, *, tool_name, arguments, project_id):
            assert tool_name == "fhir_validator"
            assert project_id == "P-100"
            return {"status": "done"}
    schema = {"type": "function", "function": {"name": "fhir_validator",
              "description": "Lookup item", "parameters": {"type": "object", "properties": {}}}}
    evaluator = OpenAICompatibleCompetenceEvaluator(
        ToolingTransport(), JsonFixtureResolver(root), tmp_path / "evidence",
        tool_executor=Tools(), tool_schemas={"fhir_validator": schema},
    )
    spec = spec_with_fixture("tools.json")
    result = evaluator.evaluate(specification=spec, test_case=spec.competence_tests[0], profile=profile())
    assert result.passed
    assert ("tool_calls", "1") in result.measured_metrics


def test_tool_call_not_allowlisted_by_fixture_is_rejected(tmp_path):
    root = tmp_path / "fixtures"
    write_fixture(root, "tools.json", {
        "messages": [{"role": "user", "content": "Do something"}],
        "tools": [], "assertions": [{"type": "contains", "value": "done"}],
    })
    call = {"id": "call-1", "type": "function", "function": {
        "name": "dangerous_action", "arguments": "{}"
    }}
    evaluator = OpenAICompatibleCompetenceEvaluator(
        FakeTransport(tool_calls=[call]), JsonFixtureResolver(root), tmp_path / "evidence",
        tool_executor=object(), tool_schemas={"dangerous_action": {}},
    )
    spec = spec_with_fixture("tools.json")
    with pytest.raises(ToolExecutionError, match="not allowlisted"):
        evaluator.evaluate(specification=spec, test_case=spec.competence_tests[0], profile=profile())


def test_synthetic_fhir_tool_checks_only_declared_minimal_profile():
    from opc_agents.model_competence_adapter import SyntheticFHIRBundleValidator
    tool = SyntheticFHIRBundleValidator()
    valid = tool.execute(
        tool_name="fhir_validator",
        arguments={"resource": {"resourceType": "Bundle", "type": "collection", "entry": []}},
        project_id="P-100",
    )
    assert valid["status"] == "VALID"
    assert "Not full HL7 FHIR R4" in valid["scope_notice"]
    invalid = tool.execute(
        tool_name="fhir_validator",
        arguments={"resource": {"resourceType": "Patient"}},
        project_id="P-100",
    )
    assert invalid["status"] == "INVALID"
    assert invalid["issues"]
