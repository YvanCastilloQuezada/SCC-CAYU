"""Composition root for cayu-app.

This module constructs and wires the application. Implement prompts, tools,
policies, environments, workflows, operations, domain rules, and integrations
in their owning packages, then connect them through the explicit registration
seams imported here.
"""

from collections.abc import Iterable

from cayu.artifacts import ArtifactStore
from cayu import CayuApp
from cayu.runtime import SupportsAsyncAclose, SupportsAsyncClose, close_on_failure
from cayu.storage import KnowledgeStore
from cayu.providers import ModelProvider
from cayu.sessions import SessionStore
from cayu.tasks import TaskStepStore, TaskStore

from agents.registration import register_agents
from agents.opportunity_gpu_registration import register_opportunity_gpu_agents
from configuration.providers import (
    configured_provider,
    validate_run_configuration as validate_run_configuration,
)
from configuration.runtime import build_runtime_options
from configuration.storage import build_stores
from environments.local import build_local_environment
from knowledge.retrieval import build_knowledge_scope
from operations.completion import register_verified_work
from operations.opportunity_tasks import register_opportunity_evaluation_task_type
from policies.context import build_tool_result_projection_policy



# --- E2E: LocalWorkspace + LocalRunner + WriteFileTool ---
from pathlib import Path as _Path
from cayu.environments import Environment as _Environment, EnvironmentSpec as _EnvironmentSpec
from cayu.runners import LocalRunner as _LocalRunner
from cayu.workspaces import LocalWorkspace as _LocalWorkspace

def _register_local_workspace(
    app,
    *,
    artifact_store=None,
    knowledge_store=None,
    knowledge_scope=None,
):
    _root = _Path(__file__).parent / "workspace"
    _root.mkdir(exist_ok=True)
    app.register_environment(
        _Environment(
            _EnvironmentSpec(name="local-dev", metadata={"kind": "local"}),
            workspace=_LocalWorkspace(_root, workspace_id="cayu-app-ws"),
            runner=_LocalRunner(_root),
            artifact_store=artifact_store,
            knowledge_store=knowledge_store,
            knowledge_access_scope=knowledge_scope,
        ),
        default=True,
    )

def build_app(
    *,
    provider: ModelProvider | None = None,
    session_store: SessionStore | None = None,
    task_store: TaskStore | None = None,
    task_step_store: TaskStepStore | None = None,
    knowledge_store: KnowledgeStore | None = None,
    owned_resources: Iterable[SupportsAsyncClose | SupportsAsyncAclose] = (),
    artifact_store: ArtifactStore | None = None,
) -> CayuApp:
    """Construct a fresh process-scoped application graph.

    Injected stores and providers are public hermetic-test seams, and they stay
    with their caller. A caller that opened resources for this app, as
    build_service() does with its stores, hands them over in ``owned_resources``
    and the app closes them once aclose() settles. The handover happens only when
    build_app() returns: if it raises, it closes the stores it opened itself, and
    resources passed in ``owned_resources`` stay with the caller. Importing this
    module never constructs the application or connects to an external service.
    """

    knowledge_scope = build_knowledge_scope()
    stores = build_stores(
        session_store=session_store,
        task_store=task_store,
        task_step_store=task_step_store,
        knowledge_store=knowledge_store,
        knowledge_scope=knowledge_scope,
    )
    # If a step below raises, the stores opened above close before the error
    # propagates, since no app exists yet to close them.
    owned_task_step_store = (
        stores.task_step_store if stores.task_step_store_owned else None
    )
    with close_on_failure(stores.configured, owned_task_step_store):
        runtime = build_runtime_options()
        app = CayuApp(
            config=runtime.config,
            session_store=stores.session_store,
            task_store=stores.task_store,
            knowledge_store=stores.knowledge_store,
            knowledge_access_scope=knowledge_scope,
            knowledge_review_namespace=runtime.knowledge_review_namespace,
            request_footprint=runtime.request_footprint,
            enable_logging=runtime.enable_logging,
            event_sinks=runtime.event_sinks,
            tool_result_projection_policy=build_tool_result_projection_policy(),
            # The app closes the stores built here, the event sinks it was
            # given (which flush their telemetry), and whatever the caller
            # handed over, once aclose() settles; other injected stores stay
            # with their caller.
            owned_resources=(
                *owned_resources,
                *(() if stores.configured is None else (stores.configured,)),
                *(() if owned_task_step_store is None else (owned_task_step_store,)),
                *runtime.event_sinks,
            ),
        )
        selected_provider = provider if provider is not None else configured_provider()
        app.register_provider(selected_provider, default=True)
        environment = build_local_environment(
            artifact_store=artifact_store,
            knowledge_store=stores.knowledge_store,
            knowledge_scope=knowledge_scope,
        )
        if environment is not None:
            app.register_environment(environment, default=True)
        _register_local_workspace(
            app,
            artifact_store=(
                None if environment is None else environment.artifact_store
            ),
            knowledge_store=stores.knowledge_store,
            knowledge_scope=knowledge_scope,
        )
        register_agents(
            app,
            provider_override=provider,
        )
        register_opportunity_gpu_agents(app)
        register_verified_work(app)
        register_opportunity_evaluation_task_type(app)
    return app
