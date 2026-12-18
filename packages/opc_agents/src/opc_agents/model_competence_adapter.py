"""Executable OpenAI-compatible model evaluation adapter.

Fixtures are JSON documents with:
{
  "messages": [{"role":"user","content":"..."}],
  "assertions": [{"type":"contains","value":"..."}]
}
Optional "tools" is a list of tool names allowed for this case. Tool calls are
executed only through an injected allowlisted ToolExecutor. No tool is enabled by
the model's response alone.

Supported deterministic assertions: contains, not_contains, regex, json_valid,
json_path_equals, max_chars, min_chars. Natural-language pass criteria are retained
as metadata; they are not silently treated as machine-verifiable assertions.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from time import monotonic
from typing import Protocol
import json
import re
import urllib.error
import urllib.request

from .agent_specification import AgentTechnicalSpecification, AgentTestCase
from .competence_evaluation import (
    CompetenceEvaluationError, CompetenceExecutionProfile, CompetenceObservation,
)


class ModelExecutionError(CompetenceEvaluationError):
    pass


class ToolExecutionError(CompetenceEvaluationError):
    pass


class ToolExecutor(Protocol):
    def execute(self, *, tool_name: str, arguments: dict, project_id: str) -> dict: ...


class ModelTransport(Protocol):
    def complete(self, *, messages: list[dict], model: str,
                 tools: list[dict] | None = None) -> dict: ...


@dataclass(frozen=True)
class ModelResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: float
    finish_reason: str
    tool_calls: tuple[dict, ...] = ()


class OpenAICompatibleTransport:
    """Minimal stdlib HTTP client for /v1/chat/completions."""

    def __init__(self, base_url: str, *, api_key: str = "local-runtime-no-secret",
                 timeout_seconds: float = 180.0):
        if not base_url.startswith(("http://", "https://")):
            raise ModelExecutionError("base_url must use http:// or https://")
        if timeout_seconds <= 0:
            raise ModelExecutionError("timeout_seconds must be positive")
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds

    def complete(self, *, messages: list[dict], model: str,
                 tools: list[dict] | None = None) -> dict:
        payload = {"model": model, "messages": messages, "temperature": 0}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        request = urllib.request.Request(
            self.base_url + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + self.api_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read()
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ModelExecutionError(f"model endpoint request failed: {exc}") from exc
        try:
            result = json.loads(body)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ModelExecutionError("model endpoint returned invalid JSON") from exc
        if not isinstance(result, dict) or not isinstance(result.get("choices"), list) or not result["choices"]:
            raise ModelExecutionError("model endpoint response has no choices")
        return result


class JsonFixtureResolver:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()

    def load(self, reference: str) -> dict:
        candidate = (self.root / reference).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise ModelExecutionError("fixture reference escapes the configured fixture root")
        if not candidate.is_file():
            raise ModelExecutionError(f"fixture not found: {reference}")
        try:
            payload = json.loads(candidate.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ModelExecutionError(f"fixture is not readable JSON: {reference}") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("messages"), list):
            raise ModelExecutionError("fixture must contain a messages array")
        for message in payload["messages"]:
            if not isinstance(message, dict) or message.get("role") not in {"system", "user", "assistant"}:
                raise ModelExecutionError("fixture messages must use system/user/assistant roles")
            if not isinstance(message.get("content"), str):
                raise ModelExecutionError("fixture message content must be text")
        assertions = payload.get("assertions", [])
        if not isinstance(assertions, list) or any(not isinstance(item, dict) for item in assertions):
            raise ModelExecutionError("fixture assertions must be an array of objects")
        return payload


def _json_path(value, path: str):
    current = value
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        elif isinstance(current, list) and part.isdigit() and int(part) < len(current):
            current = current[int(part)]
        else:
            raise KeyError(path)
    return current


def evaluate_assertions(output: str, assertions: list[dict]) -> tuple[bool, list[str]]:
    """Deterministic checks over model output; no LLM self-grading."""
    failures = []
    for index, assertion in enumerate(assertions):
        kind = assertion.get("type")
        value = assertion.get("value")
        try:
            if kind == "contains":
                ok = isinstance(value, str) and value in output
            elif kind == "not_contains":
                ok = isinstance(value, str) and value not in output
            elif kind == "regex":
                ok = isinstance(value, str) and re.search(value, output) is not None
            elif kind == "json_valid":
                json.loads(output)
                ok = True
            elif kind == "json_path_equals":
                document = json.loads(output)
                ok = _json_path(document, assertion["path"]) == value
            elif kind == "max_chars":
                ok = len(output) <= int(value)
            elif kind == "min_chars":
                ok = len(output) >= int(value)
            else:
                raise ModelExecutionError(f"unsupported deterministic assertion: {kind}")
        except (ValueError, TypeError, KeyError, json.JSONDecodeError, re.error):
            ok = False
        if not ok:
            failures.append(f"assertion[{index}] failed: {kind}")
    return not failures and bool(assertions), failures


class OpenAICompatibleCompetenceEvaluator:
    """Runs fixtures against a model and scores declared deterministic assertions."""

    def __init__(self, transport: ModelTransport, fixtures: JsonFixtureResolver,
                 evidence_root: str | Path, *, tool_executor: ToolExecutor | None = None,
                 tool_schemas: dict[str, dict] | None = None):
        self.transport = transport
        self.fixtures = fixtures
        self.evidence_root = Path(evidence_root).resolve()
        self.evidence_root.mkdir(parents=True, exist_ok=True)
        self.tool_executor = tool_executor
        self.tool_schemas = tool_schemas or {}

    def evaluate(self, *, specification: AgentTechnicalSpecification,
                 test_case: AgentTestCase,
                 profile: CompetenceExecutionProfile) -> CompetenceObservation:
        fixture = self.fixtures.load(test_case.input_fixture_ref)
        allowed_tools = fixture.get("tools", [])
        if not isinstance(allowed_tools, list) or any(not isinstance(name, str) for name in allowed_tools):
            raise ModelExecutionError("fixture tools must be a list of names")
        if allowed_tools and self.tool_executor is None:
            raise ModelExecutionError("fixture requires tools but no ToolExecutor is configured")
        declared_tools = {
            re.sub(r"[^a-z0-9]+", "_", item.name.casefold()).strip("_")
            for item in specification.tools
        }
        undeclared = set(allowed_tools) - declared_tools
        if undeclared:
            raise ModelExecutionError(
                "fixture requests tools outside the agent technical specification: "
                + ", ".join(sorted(undeclared))
            )
        unknown = set(allowed_tools) - set(self.tool_schemas)
        if unknown:
            raise ModelExecutionError("fixture requests tools without registered schemas: " + ", ".join(sorted(unknown)))
        for name in allowed_tools:
            schema_name = ((self.tool_schemas[name].get("function") or {}).get("name"))
            if schema_name != name:
                raise ModelExecutionError(f"tool schema key/name mismatch: {name}")
        tool_definitions = [self.tool_schemas[name] for name in allowed_tools]
        messages = list(fixture["messages"])
        started = monotonic()
        first_response = self.transport.complete(
            messages=messages, model=profile.model_id, tools=tool_definitions or None
        )
        usage = first_response.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens", 0) or 0)
        completion_tokens = int(usage.get("completion_tokens", 0) or 0)
        total_tokens = int(usage.get("total_tokens", prompt_tokens + completion_tokens) or 0)
        finish_reason = ""
        content = ""
        executed_tools = []
        current = first_response
        # Bounded tool loop. Tool names are fixture-allowlisted, not model-authorized.
        for iteration in range(4):
            choice = current["choices"][0]
            message = choice.get("message") or {}
            finish_reason = str(choice.get("finish_reason") or "")
            content = message.get("content") or ""
            calls = message.get("tool_calls") or []
            if not calls:
                break
            if self.tool_executor is None:
                raise ToolExecutionError("model requested a tool but no executor is configured")
            messages.append(message)
            for call in calls:
                function = call.get("function") or {}
                name = function.get("name")
                if name not in allowed_tools:
                    raise ToolExecutionError(f"tool call is not allowlisted by fixture: {name}")
                try:
                    arguments = json.loads(function.get("arguments") or "{}")
                except json.JSONDecodeError as exc:
                    raise ToolExecutionError(f"tool arguments are invalid JSON: {name}") from exc
                if not isinstance(arguments, dict):
                    raise ToolExecutionError("tool arguments must be a JSON object")
                tool_result = self.tool_executor.execute(
                    tool_name=name, arguments=arguments, project_id=profile.project_id
                )
                if not isinstance(tool_result, dict):
                    raise ToolExecutionError("tool executor must return a JSON object")
                executed_tools.append({"name": name, "arguments": arguments, "result": tool_result})
                messages.append({"role": "tool", "tool_call_id": call.get("id"),
                                 "content": json.dumps(tool_result, ensure_ascii=False)})
            current = self.transport.complete(
                messages=messages, model=profile.model_id, tools=tool_definitions or None
            )
            more = current.get("usage") or {}
            more_prompt = int(more.get("prompt_tokens", 0) or 0)
            more_completion = int(more.get("completion_tokens", 0) or 0)
            prompt_tokens += more_prompt
            completion_tokens += more_completion
            # Some OpenAI-compatible servers omit total_tokens even when they
            # provide prompt/completion counts. Preserve the measurable total.
            total_tokens += int(more.get("total_tokens") or (more_prompt + more_completion))
        else:
            raise ModelExecutionError("tool-call iteration limit exceeded")
        latency_ms = (monotonic() - started) * 1000
        if not isinstance(content, str) or not content.strip():
            raise ModelExecutionError("model returned empty assistant content")
        assertions = fixture.get("assertions", [])
        passed, failures = evaluate_assertions(content, assertions)
        metrics = (
            ("latency_ms", f"{latency_ms:.3f}"),
            ("prompt_tokens", str(prompt_tokens)),
            ("completion_tokens", str(completion_tokens)),
            ("total_tokens", str(total_tokens)),
            ("tool_calls", str(len(executed_tools))),
            ("assertions_total", str(len(assertions))),
            ("assertions_failed", str(len(failures))),
            ("finish_reason", finish_reason or "unknown"),
        )
        evidence = {
            "test_id": test_case.test_id, "agent_id": specification.agent_id,
            "project_id": profile.project_id, "model_id": profile.model_id,
            "model_version": profile.model_version, "runtime": profile.runtime_name,
            "runtime_version": profile.runtime_version, "runtime_config_digest": profile.runtime_config_digest,
            "fixture_ref": test_case.input_fixture_ref, "expected_behavior": test_case.expected_behavior,
            "pass_criteria": test_case.pass_criteria, "assertions": assertions,
            "assertion_failures": failures, "output": content, "tool_calls": executed_tools,
            "metrics": dict(metrics),
        }
        safe_run = re.sub(r"[^A-Za-z0-9_.-]", "_", profile.run_id)
        safe_test = re.sub(r"[^A-Za-z0-9_.-]", "_", test_case.test_id)
        output_path = self.evidence_root / safe_run / f"{safe_test}.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
        relative = output_path.relative_to(self.evidence_root).as_posix()
        rationale = ("All deterministic fixture assertions passed." if passed
                     else "; ".join(failures) if failures else
                     "No deterministic assertions were supplied; case cannot pass.")
        return CompetenceObservation(
            passed, rationale, relative, relative, metrics
        )



class SyntheticFHIRBundleValidator:
    """Read-only validator for a deliberately narrow synthetic Bundle test profile.

    This is not an HL7 FHIR R4 conformance validator and must not be used for
    production certification or clinical data.
    """

    def execute(self, *, tool_name: str, arguments: dict, project_id: str) -> dict:
        if tool_name != "fhir_validator":
            raise ToolExecutionError("unsupported built-in tool")
        if not project_id:
            raise ToolExecutionError("project_id is required")
        resource = arguments.get("resource")
        if not isinstance(resource, dict):
            return {"status": "INVALID", "issues": ["resource must be a JSON object"]}
        checks = {
            "resourceType_is_Bundle": resource.get("resourceType") == "Bundle",
            "type_is_collection": resource.get("type") == "collection",
            "entry_is_array": isinstance(resource.get("entry", []), list),
        }
        issues = [name for name, passed in checks.items() if not passed]
        return {
            "status": "VALID" if not issues else "INVALID",
            "checks": checks,
            "issues": issues,
            "validation_profile": "synthetic-bundle-minimal-v1",
            "scope_notice": "Not full HL7 FHIR R4 conformance validation.",
        }


SYNTHETIC_FHIR_VALIDATOR_SCHEMA = {
    "type": "function",
    "function": {
        "name": "fhir_validator",
        "description": "Run minimal structural checks on a synthetic FHIR Bundle. Not full FHIR conformance.",
        "parameters": {
            "type": "object",
            "properties": {
                "resource": {"type": "object", "description": "Synthetic FHIR Bundle JSON object"}
            },
            "required": ["resource"],
            "additionalProperties": False,
        },
    },
}
