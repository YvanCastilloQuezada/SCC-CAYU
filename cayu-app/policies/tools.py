"""Tool exposure and authorization policy for registered specialists."""

from cayu.tools import (
    DenyPatternRule,
    EveryCallRule,
    ParameterConstrainedToolPolicy,
    RequiredFieldRule,
    StaticToolExposurePolicy,
    StaticToolPolicy,
    ToolExposurePolicy,
    ToolPolicy,
    ToolPolicyDecision,
)
from cayu.runtime import ExecutionProfileBehaviorIdentity

_TOOL_POLICY_IDENTITY = ExecutionProfileBehaviorIdentity(
    name="cayu-app.standard.tool_policy",
    behavior_version="2",
    implementation_version="2",
)


def build_tool_policy(external_tool_names: tuple[str, ...]) -> ToolPolicy:
    """Authorize safe reads and pause before selected external effects."""

    rules = {}
    rules["ask_user"] = (RequiredFieldRule("question"),)
    if "remember_knowledge" in external_tool_names:
        rules["remember_knowledge"] = (DenyPatternRule("text", patterns=(r"(?s).*",)),)
    for name in external_tool_names:
        rules.setdefault(name, (EveryCallRule(),))
    if rules:
        return ParameterConstrainedToolPolicy(
            rules,
            decision=ToolPolicyDecision.REQUIRE_APPROVAL,
            execution_profile_identity=_TOOL_POLICY_IDENTITY,
        )
    return StaticToolPolicy(deny=external_tool_names)


def build_tool_exposure_policy(tools: tuple[str, ...]) -> ToolExposurePolicy:
    """Expose one explicit list; registration alone never grants model visibility."""

    return StaticToolExposurePolicy(profile_id="standard-local-v1", tools=tools)
