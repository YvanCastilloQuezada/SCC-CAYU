"""Tool exposure and authorization policy for registered specialists."""

from cayu.tools import (
    ApprovalFloorToolPolicy,
    EnvironmentScopedToolPolicy,
    ToolPolicy,
)


def build_tool_policy(
    external_tool_names: tuple[str, ...],
    *,
    tool_names: tuple[str, ...],
) -> ToolPolicy:
    """Scope tools to trusted CAYU environments and require review for knowledge writes.

    File writes are unattended only inside the explicitly registered local-dev
    workspace. They are denied in the artifact-only local environment and in
    every unregistered environment. Knowledge additions retain a per-call
    approval floor.
    """
    allowed_environments = {
        name: ("local", "local-dev")
        for name in tool_names
    }
    if "write_file" in allowed_environments:
        allowed_environments["write_file"] = ("local-dev",)

    scoped = EnvironmentScopedToolPolicy(allow=allowed_environments)
    if not external_tool_names:
        return scoped

    approval_reasons = {
        name: "Knowledge changes require explicit review before they are stored."
        for name in external_tool_names
    }
    return ApprovalFloorToolPolicy(
        tools=approval_reasons,
        inner=scoped,
    )


def build_tool_exposure_policy(tools: tuple[str, ...]):
    """Expose one explicit list; registration alone never grants model visibility."""

    from cayu.tools import StaticToolExposurePolicy

    return StaticToolExposurePolicy(profile_id="standard-local-v1", tools=tools)
