from cayu.tools import WriteFileTool
"""Native model-callable tools selected for the starter agent."""

from cayu.runtime import ExecutionProfileBehaviorIdentity
from cayu.tools import (
    ListArtifactsTool,
    ListKnowledgeTool,
    ReadFileTool,
    ReadKnowledgeTool,
    RememberKnowledgePolicy,
    RememberKnowledgeTool,
    SearchKnowledgeTool,
    UserInputTool,
)
from cayu import Tool

from knowledge.retrieval import KNOWLEDGE_NAMESPACE

_REMEMBER_KNOWLEDGE_IDENTITY = ExecutionProfileBehaviorIdentity(
    name="cayu-app.standard.remember_knowledge",
    behavior_version="1",
    implementation_version="1",
)


def build_agent_tools() -> tuple[Tool, ...]:
    """Construct the safe local tools selected by the scaffold plan."""

    tools: list[Tool] = []
    # read_file(artifact_id=...) also pages through a large tool result that
    # policies/context.py stored as an artifact.
    tools.extend((ListArtifactsTool(), ReadFileTool(), WriteFileTool()))
    tools.extend(
        (
            ListKnowledgeTool(),
            SearchKnowledgeTool(default_namespace=KNOWLEDGE_NAMESPACE),
            ReadKnowledgeTool(),
            RememberKnowledgeTool(
                spec=RememberKnowledgeTool.spec.model_copy(
                    update={
                        "execution_profile_identity": _REMEMBER_KNOWLEDGE_IDENTITY,
                    },
                    deep=True,
                ),
                policy=RememberKnowledgePolicy(
                    default_namespace=KNOWLEDGE_NAMESPACE,
                ),
            ),
        )
    )
    tools.append(UserInputTool())
    return tuple(tools)


def external_effect_tool_names() -> tuple[str, ...]:
    """Return tools whose calls pause for approval under policies/tools.py.

    To make a tool ask a person before it acts, add its name here (or generate it
    with ``cayu generate tool NAME --effect external``, which does this for you).
    """

    return ("remember_knowledge",)
