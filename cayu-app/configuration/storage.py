"""Construct the application's durable stores from the configured database.

CAYU_DATABASE_URL selects PostgreSQL for deployments. Without it the stores use
local SQLite at data/cayu.db under the project root, whatever the working
directory. The Cayu CLI reads CAYU_DATABASE_URL first too, then
[tool.cayu.session_store], so the app, `cayu session`, `cayu serve`, and Evals
use the same database. A maintained product service also keeps its product
operation records there.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from cayu.storage import (
    ApplicationStores,
    KnowledgeAccessScope,
    KnowledgeStore,
    PostgresTaskStepStore,
    SQLiteTaskStepStore,
    configured_database_url,
    open_application_stores,
)
from cayu.storage.targets import application_store_target
from cayu.runtime import close_on_failure
from cayu.sessions import SessionStore
from cayu.tasks import TaskStepStore, TaskStore

from configuration.settings import configured_public_authority_alias_codec

if TYPE_CHECKING:
    from cayu.server import ProductOperationStore

LOCAL_DATABASE_PATH = Path(__file__).resolve().parents[1] / "data" / "cayu.db"


@dataclass(frozen=True, slots=True)
class ProjectStores:
    session_store: SessionStore
    task_store: TaskStore | None
    task_step_store: TaskStepStore | None
    task_step_store_owned: bool
    knowledge_store: KnowledgeStore | None
    # Stores built here and their shared connection pool; close() releases them.
    configured: ApplicationStores | None
    product_store: ProductOperationStore | None = None


def build_stores(
    *,
    session_store: SessionStore | None = None,
    task_store: TaskStore | None = None,
    task_step_store: TaskStepStore | None = None,
    knowledge_store: KnowledgeStore | None = None,
    knowledge_scope: KnowledgeAccessScope | None = None,
    product_store: ProductOperationStore | None = None,
    product_operations: bool = False,
) -> ProjectStores:
    """Build the configured stores unless a caller injects hermetic test stores.

    ``product_operations=True`` also builds the maintained service's product
    operation store in the same database and connection pool.
    """

    if knowledge_scope is None and knowledge_store is not None:
        raise ValueError("knowledge_store requires the knowledge capability")
    build_tasks = task_store is None
    build_task_steps = task_step_store is None and build_tasks
    build_knowledge = knowledge_scope is not None and knowledge_store is None
    build_product = product_operations and product_store is None
    if (
        session_store is not None
        and not build_tasks
        and not build_task_steps
        and not build_knowledge
        and not build_product
    ):
        return ProjectStores(
            session_store,
            task_store,
            task_step_store,
            False,
            knowledge_store,
            configured=None,
            product_store=product_store,
        )
    configured = open_application_stores(
        configured_database_url(),
        sqlite_path=LOCAL_DATABASE_PATH,
        tasks=build_tasks,
        knowledge_scope=knowledge_scope if build_knowledge else None,
        product_operations=build_product,
        public_authority_alias_codec=configured_public_authority_alias_codec(),
    )
    resolved_task_step_store = task_step_store
    if build_task_steps:
        target = application_store_target(
            configured_database_url(),
            sqlite_path=LOCAL_DATABASE_PATH,
        )
        with close_on_failure(configured):
            if target.backend.value == "sqlite":
                resolved_task_step_store = SQLiteTaskStepStore(target.sqlite_path)
            else:
                resolved_task_step_store = PostgresTaskStepStore(
                    target.postgres_dsn,
                    max_size=1,
                )
    return ProjectStores(
        session_store=(
            session_store if session_store is not None else configured.session_store
        ),
        task_store=configured.task_store if build_tasks else task_store,
        task_step_store=resolved_task_step_store,
        task_step_store_owned=build_task_steps,
        knowledge_store=(
            configured.knowledge_store if build_knowledge else knowledge_store
        ),
        configured=configured,
        product_store=configured.product_store if build_product else product_store,
    )
