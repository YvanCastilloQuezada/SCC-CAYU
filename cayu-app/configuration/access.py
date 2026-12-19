"""CAYU-native resource authorization for the local SCC IPC principal."""
from __future__ import annotations

import re

from cayu.resource_access import (
    ResourceAccessDecision,
    ResourceAccessDenied,
    ResourceAccessGrant,
    ResourceAccessPolicy,
)
from cayu.sessions import SessionAccessRule, SessionAccessScope, SessionAccessSelector

_PROJECT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,255}$")
_SUBJECT_PREFIX = "scc-service:"


class SCCIPCResourceAccessPolicy(ResourceAccessPolicy):
    """Grant the admitted SCC IPC principal access only to one project's tasks."""

    @property
    def authority(self) -> str:
        return "cayu-app.scc-ipc"

    async def resolve(self, subject: str) -> ResourceAccessDecision:
        if not isinstance(subject, str) or not subject.startswith(_SUBJECT_PREFIX):
            raise ResourceAccessDenied()
        project_id = subject[len(_SUBJECT_PREFIX):]
        if not _PROJECT_ID.fullmatch(project_id):
            raise ResourceAccessDenied()
        project_rule = SessionAccessRule(
            selectors=(SessionAccessSelector(key="project_id", values=(project_id,)),)
        )
        task_scope = SessionAccessScope(
            read=(project_rule,),
            create=(project_rule,),
            modify=(project_rule,),
            execute=(project_rule,),
            protected_label_keys=("project_id",),
        )
        return ResourceAccessDecision(
            grant=ResourceAccessGrant(tasks=task_scope),
            revision=1,
        )


def build_scc_ipc_resource_access_policy() -> SCCIPCResourceAccessPolicy:
    return SCCIPCResourceAccessPolicy()
