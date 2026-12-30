"""Test: Autonomous lifecycle caller determines next pending phase."""
from __future__ import annotations

import pytest
from unittest.mock import MagicMock

from opc_agents.lifecycle_caller import LifecycleCaller, LifecycleCallerError
from opc_agents.specification_prompt_plan import SpecificationPromptPlan, SpecificationPromptEntry
from opc_agents.specification_bundle_store import SpecificationBundleStore


def _make_mock_manifest(section_id: str) -> MagicMock:
    manifest = MagicMock()
    manifest.to_dict.return_value = {"manifest_id": f"m-{section_id}", "digest_sha256": "a" * 64}
    return manifest


def _make_mock_assignment(section_id: str) -> MagicMock:
    assignment = MagicMock()
    assignment.to_dict.return_value = {"task_id": f"t-{section_id}", "agent_id": "agent-1"}
    return assignment


def _make_prompt_plan(route: str, sections: list[str]) -> SpecificationPromptPlan:
    entries = tuple(
        SpecificationPromptEntry(
            route=route,
            section_id=sec,
            agent_id="agent-1",
            manifest=_make_mock_manifest(sec),
            assignment=_make_mock_assignment(sec),
            prompt_test=MagicMock(passed=True)
        )
        for sec in sections
    )
    return SpecificationPromptPlan(
        contract="scc.opc.prompt_plan.v1",
        project_id="proj-001",
        request_id="req-001",
        route=route,
        catalog_version="1.0.0",
        entries=entries,
        digest_sha256="b" * 64,
    )


def test_lifecycle_caller_gets_first_pending_section():
    """Caller determines the first section that is not yet completed."""
    bundle_store = MagicMock(spec=SpecificationBundleStore)
    bundle_store.list_for_request.return_value = []  # No bundles exist yet
    
    caller = LifecycleCaller(bundle_store=bundle_store)
    plan = _make_prompt_plan("A", ["functional", "technical", "data"])
    
    task_input = caller.get_next_task_input("proj-001", "req-001", plan)
    
    assert task_input is not None
    assert task_input["section_id"] == "functional"
    assert task_input["agent_id"] == "agent-1"


def test_lifecycle_caller_skips_completed_sections():
    """Caller skips sections that are already in the completed bundle."""
    bundle_store = MagicMock(spec=SpecificationBundleStore)
    mock_bundle = MagicMock()
    mock_bundle.contributions = [{"section": "functional"}]
    bundle_store.list_for_request.return_value = [mock_bundle]
    
    caller = LifecycleCaller(bundle_store=bundle_store)
    plan = _make_prompt_plan("A", ["functional", "technical", "data"])
    
    task_input = caller.get_next_task_input("proj-001", "req-001", plan)
    
    assert task_input is not None
    # Should skip 'functional' and target 'technical'
    assert task_input["section_id"] == "technical"


def test_lifecycle_caller_returns_none_when_all_sections_done():
    """Caller returns None when all planned sections are already in the bundle."""
    bundle_store = MagicMock(spec=SpecificationBundleStore)
    mock_bundle = MagicMock()
    mock_bundle.contributions = [
        {"section": "functional"},
        {"section": "technical"},
        {"section": "data"}
    ]
    bundle_store.list_for_request.return_value = [mock_bundle]
    
    caller = LifecycleCaller(bundle_store=bundle_store)
    plan = _make_prompt_plan("A", ["functional", "technical", "data"])
    
    task_input = caller.get_next_task_input("proj-001", "req-001", plan)
    
    assert task_input is None  # Nothing left to dispatch


def test_lifecycle_caller_raises_on_empty_plan():
    """Caller raises an error if the prompt plan has no entries."""
    bundle_store = MagicMock(spec=SpecificationBundleStore)
    caller = LifecycleCaller(bundle_store=bundle_store)
    
    plan = SpecificationPromptPlan(
        contract="scc.opc.prompt_plan.v1",
        project_id="proj-001",
        request_id="req-001",
        route="A",
        catalog_version="1.0.0",
        entries=(),
        digest_sha256="b" * 64,
    )
    
    with pytest.raises(LifecycleCallerError, match="Prompt plan has no entries to execute"):
        caller.get_next_task_input("proj-001", "req-001", plan)
