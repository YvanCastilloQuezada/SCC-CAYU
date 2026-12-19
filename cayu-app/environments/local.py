"""Safe local artifacts and knowledge environment."""

from pathlib import Path

from cayu.artifacts import ArtifactStore, LocalArtifactStore
from cayu.environments import Environment, EnvironmentSpec
from cayu.runtime import ExecutionProfileBehaviorIdentity
from cayu.storage import KnowledgeAccessScope, KnowledgeStore

_PROJECT_ROOT = Path(__file__).parents[1]
_LOCAL_ENVIRONMENT_IDENTITY = ExecutionProfileBehaviorIdentity(
    name="cayu-app.standard.local_environment",
    behavior_version="1",
    implementation_version="1",
)


def build_local_environment(
    *,
    artifact_store: ArtifactStore | None,
    knowledge_store: KnowledgeStore | None,
    knowledge_scope: KnowledgeAccessScope | None,
) -> Environment | None:
    """Construct local collaborators without granting runner, network, or vault authority."""

    selected_artifacts = artifact_store
    if selected_artifacts is None:
        selected_artifacts = LocalArtifactStore(
            _PROJECT_ROOT / "data" / "artifacts",
            store_id="standard-local-artifacts",
        )
    if selected_artifacts is None and knowledge_store is None:
        return None
    return Environment(
        EnvironmentSpec(
            name="local",
            execution_profile_identity=_LOCAL_ENVIRONMENT_IDENTITY,
            metadata={
                "profile": "standard-local-v1",
                "runner": "unavailable",
                "network": "unavailable",
            },
        ),
        artifact_store=selected_artifacts,
        knowledge_store=knowledge_store,
        knowledge_access_scope=knowledge_scope,
    )


from cayu import CayuApp
from cayu.runners import LocalRunner
from cayu.workspaces import LocalWorkspace

_LOCAL_WORKSPACE_ENVIRONMENT_IDENTITY = ExecutionProfileBehaviorIdentity(
    name="cayu-app.standard.local_workspace_environment",
    behavior_version="1",
    implementation_version="1",
)


def register_local_workspace(
    app: CayuApp,
    *,
    artifact_store: ArtifactStore | None,
    knowledge_store: KnowledgeStore | None,
    knowledge_scope: KnowledgeAccessScope | None,
) -> None:
    """Register the stable local-dev workspace/runner environment."""
    root = Path(__file__).resolve().parents[1] / "workspace"
    root.mkdir(exist_ok=True)
    app.register_environment(
        Environment(
            EnvironmentSpec(
                name="local-dev",
                execution_profile_identity=_LOCAL_WORKSPACE_ENVIRONMENT_IDENTITY,
                metadata={"kind": "local"},
            ),
            workspace=LocalWorkspace(root, workspace_id="cayu-app-ws"),
            runner=LocalRunner(root),
            artifact_store=artifact_store,
            knowledge_store=knowledge_store,
            knowledge_access_scope=knowledge_scope,
        ),
        default=True,
    )
