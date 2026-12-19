from __future__ import annotations

import ast
from pathlib import Path


SOURCE = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "opc_agents"
    / "cayu_opportunity_workflow.py"
)


def _workflow_tree() -> ast.Module:
    return ast.parse(SOURCE.read_text(encoding="utf-8"))


def test_child_steps_never_attach_the_parent_task_lease():
    tree = _workflow_tree()
    step_options = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "StepRunOptions"
    ]
    assert len(step_options) == 1
    forbidden = {"task_id", "task_worker_id", "task_lease_expires_at"}
    assert all(
        keyword.arg not in forbidden
        for call in step_options
        for keyword in call.keywords
    )


def test_all_five_agent_steps_use_the_same_workflow_options():
    tree = _workflow_tree()
    step_calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "step"
    ]
    assert len(step_calls) == 5
    assert all(
        any(keyword.arg == "run_options" for keyword in call.keywords)
        for call in step_calls
    )


def test_artifact_environment_default_matches_the_registered_local_environment():
    tree = _workflow_tree()
    workflow_class = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef)
        and node.name == "OpportunityEvaluationWorkflow"
    )
    init = next(
        node for node in workflow_class.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "__init__"
    )
    defaults = {
        arg.arg: default
        for arg, default in zip(
            init.args.args[-len(init.args.defaults):],
            init.args.defaults,
        )
    }
    assert ast.literal_eval(defaults["environment_name"]) == "local"
