"""Trusted, digest-bound SCC lifecycle context assembly.

This module composes existing project, plan, task, project-memory and Copilot
records. It does not create memory, approve work, select agents or dispatch tasks.
The principal identifier must come from the authenticated server-side identity
resolver, never from a model-generated prompt or request body.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from dataclasses import asdict, dataclass
from typing import Any

from .copilot_memory import CopilotMemoryStore
from .errors import ValidationError
from .project_director import ProjectDirectorStore
from .project_memory import ProjectMemoryStore
from .store import SQLiteStore
from .lifecycle_stages import LIFECYCLE_STAGE_IDS, require_lifecycle_stage_id
from .phase_identity import canonical_route_a


class LifecycleContextError(ValueError):
    """Raised when authoritative lifecycle context is incomplete or inconsistent."""


@dataclass(frozen=True, slots=True)
class SpecificationContextEnvelope:
    """Read-only, digest-bound SCC context for one Route A specification phase."""

    contract: str
    schema_version: int
    principal_id: str
    project_id: str
    request_id: str
    route_id: str
    route_phase_id: str
    route_phase_name: str
    lifecycle_stage_id: str
    phase_identity: dict[str, Any]
    intake: dict[str, Any]
    intake_digest_sha256: str
    route_progress: dict[str, Any]
    lifecycle_context: dict[str, Any]
    context_digest: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class AssembledLifecycleContext:
    schema_version: int
    principal_id: str
    request_id: str
    stage_id: str
    project: dict[str, Any]
    objective: dict[str, Any]
    plan_revision: dict[str, Any]
    plan_tasks: tuple[dict[str, Any], ...]
    current_task: dict[str, Any]
    project_memory: tuple[dict[str, Any], ...]
    copilot_session_id: str | None
    copilot_history: tuple[dict[str, str], ...]
    context_digest: str
    route_id: str | None = None
    route_phase_id: str | None = None
    enterprise_stage: int | None = None
    route_progress: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class LifecycleContextAssembler:
    """Resolve one consistent project context from canonical SCC stores."""

    SCHEMA_VERSION = 1

    def __init__(
        self,
        *,
        core: SQLiteStore,
        director: ProjectDirectorStore,
        project_memory: ProjectMemoryStore,
        copilot_memory: CopilotMemoryStore,
    ) -> None:
        self.core = core
        self.director = director
        self.project_memory = project_memory
        self.copilot_memory = copilot_memory

    @staticmethod
    def _required(value: str, field: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise LifecycleContextError(f"{field} must be a non-empty string")
        return value.strip()

    @staticmethod
    def _digest(value: dict[str, Any]) -> str:
        encoded = json.dumps(
            value, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    @staticmethod
    def resolve_route_intake(
        database: str | Path, *, project_id: str, request_id: str
    ) -> dict[str, Any]:
        """Read the exact immutable project/request intake and verify its digest."""
        project = LifecycleContextAssembler._required(project_id, "project_id")
        request = LifecycleContextAssembler._required(request_id, "request_id")
        db_path = Path(database).expanduser().resolve()
        if not db_path.is_file():
            raise LifecycleContextError("canonical project-intake database is unavailable")
        with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True, timeout=10)) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(
                """SELECT lifecycle_route,status,content_json,content_digest_sha256
                   FROM scc_project_intakes WHERE project_id=? AND request_id=?""",
                (project, request),
            ).fetchall()
        if len(rows) != 1:
            raise LifecycleContextError("exactly one persisted project intake is required for route resolution")
        row = rows[0]
        try:
            content = json.loads(row["content_json"])
        except (TypeError, json.JSONDecodeError):
            raise LifecycleContextError("persisted project intake is malformed") from None
        if not isinstance(content, dict):
            raise LifecycleContextError("persisted project intake must be an object")
        digest = hashlib.sha256(json.dumps(
            content, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")).hexdigest()
        if digest != row["content_digest_sha256"]:
            raise LifecycleContextError("persisted project intake digest is invalid")
        route = row["lifecycle_route"]
        if (
            row["status"] != "ROUTE_SELECTED" or route not in {"A", "B", "C"}
            or content.get("status") != row["status"]
            or content.get("lifecycle_route") != route
        ):
            raise LifecycleContextError("project intake has no consistent selected A/B/C route")
        if content.get("project_id") != project or content.get("request_id") != request:
            raise LifecycleContextError("persisted project intake identity does not match requested scope")
        return {
            "route_id": route,
            "intake": content,
            "intake_digest_sha256": digest,
        }

    @staticmethod
    def resolve_preparation_route(
        database: str | Path, *, project_id: str, request_id: str
    ) -> dict[str, Any]:
        """Resolve the existing stage-8 route mapping from verified intake."""
        intake = LifecycleContextAssembler.resolve_route_intake(
            database, project_id=project_id, request_id=request_id,
        )
        route = intake["route_id"]
        phase_by_route = {
            "A": "ESPECIFICACION_LINEA_BASE",
            "B": "ARQUITECTURA_PLAN_OBJETIVO",
            "C": "DESIGN_PACKAGE_BASELINE_INTEGRADA",
        }
        phase = phase_by_route[route]
        phases = intake["intake"].get("lifecycle_phases")
        if not isinstance(phases, list) or phase not in phases:
            raise LifecycleContextError("selected route catalog does not contain its stage-8 preparation phase")
        return {"route_id": route, "route_phase_id": phase, "enterprise_stage": 8}

    @staticmethod
    def resolve_route_progress(
        database: str | Path, *, project_id: str, request_id: str, route: str,
    ) -> dict[str, Any]:
        """Resolve accepted phase progress from the existing canonical route ledgers.

        Reads are read-only. A/B/C stores remain authoritative; this method does
        not create records, infer acceptance from dossier existence, or mutate gates.
        B/C stages count as accepted only when their exact review is digest-valid
        and bound to a persisted SCC decision.
        """
        project = LifecycleContextAssembler._required(project_id, "project_id")
        request = LifecycleContextAssembler._required(request_id, "request_id")
        selected = LifecycleContextAssembler._required(route, "route").upper()
        if selected not in {"A", "B", "C"}:
            raise LifecycleContextError("route progress supports only A, B or C")
        db_path = Path(database).expanduser().resolve()
        if not db_path.is_file():
            raise LifecycleContextError("canonical SCC database is unavailable")
        try:
            db = sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True, timeout=10)
            db.row_factory = sqlite3.Row
            if selected == "A":
                rows = db.execute(
                    """SELECT phase_id,route,state,digest_sha256,decided_by,decided_at
                       FROM route_a_phase_records
                       WHERE project_id=? AND request_id=? ORDER BY CAST(SUBSTR(phase_id,2) AS INTEGER)""",
                    (project, request),
                ).fetchall()
                phase_ids = [f"A{i}" for i in range(1, 13)]
                records = {row["phase_id"]: row for row in rows}
                if set(records) - set(phase_ids):
                    raise LifecycleContextError("Route A ledger contains an unknown canonical phase")
                phases = []
                blocked = False
                for phase_id in phase_ids:
                    row = records.get(phase_id)
                    state = "PENDING" if row is None else row["state"]
                    if state not in {"PENDING", "ACCEPTED", "REJECTED"}:
                        raise LifecycleContextError("Route A ledger contains an invalid phase state")
                    if row is not None and row["route"] != "ROUTE_A":
                        raise LifecycleContextError("Route A ledger record has an invalid route identity")
                    if row is not None and (
                        not isinstance(row["digest_sha256"], str)
                        or len(row["digest_sha256"]) != 64
                        or any(ch not in "0123456789abcdef" for ch in row["digest_sha256"])
                    ):
                        raise LifecycleContextError(f"{phase_id} ledger digest is invalid")
                    if blocked and state == "ACCEPTED":
                        raise LifecycleContextError("Route A ledger contains acceptance beyond an unaccepted predecessor")
                    if state != "ACCEPTED":
                        blocked = True
                    phases.append({
                        "phase_id": phase_id, "state": state,
                        "digest_sha256": None if row is None else row["digest_sha256"],
                        "decided_by": None if row is None else row["decided_by"],
                        "decided_at": None if row is None else row["decided_at"],
                    })
            else:
                prefix = "route_b" if selected == "B" else "route_c"
                max_stage = 7 if selected == "B" else 12
                phases = []
                blocked = False
                for stage in range(1, max_stage + 1):
                    dossiers = db.execute(
                        f"""SELECT dossier_id,digest_sha256,content_json
                            FROM {prefix}_dossiers
                            WHERE project_id=? AND request_id=? AND stage=?""",
                        (project, request, stage),
                    ).fetchall()
                    if len(dossiers) > 1:
                        raise LifecycleContextError(
                            f"Route {selected} stage {stage} has multiple dossier versions; explicit version selection is required"
                        )
                    state = "PENDING"
                    dossier_digest = None
                    review_id = None
                    decision_id = None
                    if dossiers:
                        dossier = dossiers[0]
                        try:
                            content = json.loads(dossier["content_json"])
                        except (TypeError, ValueError, json.JSONDecodeError):
                            raise LifecycleContextError(f"Route {selected}{stage} dossier is malformed") from None
                        claimed = content.pop("digest_sha256", None)
                        actual = hashlib.sha256(json.dumps(
                            content, ensure_ascii=False, sort_keys=True,
                            separators=(",", ":"), allow_nan=False,
                        ).encode("utf-8")).hexdigest()
                        if (
                            claimed != actual or dossier["digest_sha256"] != actual
                            or content.get("project_id") != project
                            or content.get("request_id") != request
                            or content.get("stage") != stage
                        ):
                            raise LifecycleContextError(f"Route {selected}{stage} dossier identity or digest is invalid")
                        dossier_digest = actual
                        review_rows = db.execute(
                            f"""SELECT review_id,content_json,dossier_digest_sha256,review_digest_sha256
                                FROM {prefix}_reviews WHERE dossier_id=?""",
                            (dossier["dossier_id"],),
                        ).fetchall()
                        if len(review_rows) > 1:
                            raise LifecycleContextError(
                                f"Route {selected}{stage} has multiple reviews; explicit review selection is required"
                            )
                        if review_rows:
                            review = review_rows[0]
                            try:
                                review_content = json.loads(review["content_json"])
                            except (TypeError, ValueError, json.JSONDecodeError):
                                raise LifecycleContextError(f"Route {selected}{stage} review is malformed") from None
                            review_claimed = review_content.pop("digest_sha256", None)
                            review_actual = hashlib.sha256(json.dumps(
                                review_content, ensure_ascii=False, sort_keys=True,
                                separators=(",", ":"), allow_nan=False,
                            ).encode("utf-8")).hexdigest()
                            review_id = review["review_id"]
                            if (
                                review_claimed != review_actual
                                or review["review_digest_sha256"] != review_actual
                                or review_content.get("review_id") != review_id
                                or review_content.get("project_id") != project
                                or review_content.get("request_id") != request
                                or review_content.get("stage") != stage
                                or review_content.get("dossier_digest_sha256") != actual
                                or review["dossier_digest_sha256"] != actual
                            ):
                                raise LifecycleContextError(f"Route {selected}{stage} review integrity or scope is invalid")
                            binding = db.execute(
                                f"""SELECT decision_id,decision_record_digest_sha256
                                    FROM {prefix}_review_decision_bindings WHERE review_id=?""",
                                (review_id,),
                            ).fetchone()
                            if (
                                review_content.get("decision") in {"ACCEPTED", "ACCEPTED_WITH_CONDITIONS"}
                                and binding is not None
                            ):
                                decision_id = binding["decision_id"]
                                decision_row = db.execute(
                                    """SELECT * FROM governance_decisions
                                       WHERE decision_id=?""",
                                    (decision_id,),
                                ).fetchone()
                                transition_row = db.execute(
                                    """SELECT * FROM lifecycle_transitions
                                       WHERE decision_id=? AND project_id=? AND request_id=?
                                         AND route=? AND stage=? AND dossier_digest_sha256=?""",
                                    (decision_id, project, request, selected, stage, actual),
                                ).fetchone()
                                if decision_row is None or transition_row is None:
                                    raise LifecycleContextError(
                                        f"Route {selected}{stage} binding has no exact persisted SCC decision and transition"
                                    )
                                decision = dict(decision_row)
                                decision_body = {
                                    key: decision[key] for key in (
                                        "decision_id", "idempotency_key", "project_id", "request_id",
                                        "route", "stage", "dossier_digest_sha256", "decision",
                                        "rationale", "actor_id", "actor_type", "created_at",
                                    )
                                }
                                if (
                                    LifecycleContextAssembler._digest(decision_body) != decision["record_digest_sha256"]
                                    or decision["record_digest_sha256"] != binding["decision_record_digest_sha256"]
                                    or decision["decision"] != "APPROVED"
                                    or decision["actor_type"] != "HUMAN"
                                    or decision["project_id"] != project
                                    or decision["request_id"] != request
                                    or decision["route"] != selected
                                    or decision["stage"] != stage
                                    or decision["dossier_digest_sha256"] != actual
                                ):
                                    raise LifecycleContextError(
                                        f"Route {selected}{stage} SCC decision integrity or scope is invalid"
                                    )
                                transition = dict(transition_row)
                                transition_body = {
                                    key: transition[key] for key in (
                                        "transition_id", "idempotency_key", "decision_id",
                                        "project_id", "request_id", "route", "stage",
                                        "dossier_digest_sha256", "approval_record_digest_sha256",
                                        "actor_id", "created_at",
                                    )
                                }
                                if (
                                    LifecycleContextAssembler._digest(transition_body) != transition["transition_digest_sha256"]
                                    or transition["approval_record_digest_sha256"] != decision["record_digest_sha256"]
                                    or transition["decision_id"] != decision_id
                                    or transition["project_id"] != project
                                    or transition["request_id"] != request
                                    or transition["route"] != selected
                                    or transition["stage"] != stage
                                    or transition["dossier_digest_sha256"] != actual
                                ):
                                    raise LifecycleContextError(
                                        f"Route {selected}{stage} SCC transition integrity or scope is invalid"
                                    )
                                if (
                                    not isinstance(binding["decision_record_digest_sha256"], str)
                                    or len(binding["decision_record_digest_sha256"]) != 64
                                    or any(ch not in "0123456789abcdef" for ch in binding["decision_record_digest_sha256"])
                                ):
                                    raise LifecycleContextError(f"Route {selected}{stage} SCC decision binding digest is invalid")
                                state = "ACCEPTED"
                            else:
                                state = "PENDING_SCC_ACCEPTANCE"
                    if blocked and state == "ACCEPTED":
                        raise LifecycleContextError(
                            f"Route {selected} contains acceptance beyond an unaccepted predecessor"
                        )
                    if state != "ACCEPTED":
                        blocked = True
                    phases.append({
                        "phase_id": f"{selected}{stage}", "state": state,
                        "digest_sha256": dossier_digest,
                        "review_id": review_id, "decision_id": decision_id,
                    })
            db.close()
        except sqlite3.OperationalError as exc:
            raise LifecycleContextError(
                f"canonical Route {selected} ledger is unavailable or incomplete: {exc}"
            ) from exc
        accepted = sum(item["state"] == "ACCEPTED" for item in phases)
        next_phase = phases[accepted]["phase_id"] if accepted < len(phases) else None
        payload = {
            "schema_version": 1, "project_id": project, "request_id": request,
            "route_id": selected, "phase_count": len(phases),
            "accepted_count": accepted, "next_phase_id": next_phase,
            "status": "COMPLETE" if accepted == len(phases) else (
                "BLOCKED" if any(item["state"] in {"REJECTED", "PENDING_SCC_ACCEPTANCE"} for item in phases)
                else "IN_PROGRESS"
            ),
            "phases": phases,
        }
        payload["progress_digest"] = LifecycleContextAssembler._digest(payload)
        return payload

    def assemble_specification_context(
        self,
        *,
        principal_id: str,
        project_id: str,
        request_id: str,
        objective_id: str,
        plan_id: str,
        task_id: str,
        target_phase_id: str,
        copilot_session_id: str | None = None,
        memory_query: str | None = None,
        memory_limit: int = 20,
    ) -> SpecificationContextEnvelope:
        """Build the trusted A6/A7 producer context from existing SCC records.

        Only the next Route A phase may be prepared. This is a read-only
        projection: it does not create phase evidence, approve artifacts,
        freeze a Snapshot, authorize execution or enqueue CAYU work.
        """
        phase_names = {
            "A6": "DECISION_INVERSION_SCC",
            "A7": "DEFINICION_PRODUCTO_REQUISITOS",
        }
        if target_phase_id not in phase_names:
            raise LifecycleContextError(
                "specification context currently supports Route A phases A6 and A7 only"
            )
        intake = self.resolve_route_intake(
            self.core.database, project_id=project_id, request_id=request_id,
        )
        if intake["route_id"] != "A":
            raise LifecycleContextError("Route A specification context cannot be used for Route B or C")
        phases = intake["intake"].get("lifecycle_phases")
        phase_index = int(target_phase_id[1:]) - 1
        if (
            not isinstance(phases, list)
            or len(phases) != 12
            or phases[phase_index] != phase_names[target_phase_id]
        ):
            raise LifecycleContextError(
                "persisted Route A intake does not match the canonical A6/A7 phase catalog"
            )

        progress = self.resolve_route_progress(
            self.core.database, project_id=project_id,
            request_id=request_id, route="A",
        )
        if (
            progress.get("status") != "IN_PROGRESS"
            or progress.get("next_phase_id") != target_phase_id
        ):
            raise LifecycleContextError(
                f"{target_phase_id} is not eligible for specification context; "
                f"status={progress.get('status')}, next_phase_id={progress.get('next_phase_id')}"
            )
        progress_phases = progress.get("phases")
        if (
            not isinstance(progress_phases, list)
            or len(progress_phases) != 12
            or not isinstance(progress_phases[phase_index], dict)
            or progress_phases[phase_index].get("state") != "PENDING"
        ):
            raise LifecycleContextError(
                "target Route A phase must be pending and not previously rejected or accepted"
            )
        prior_phases = progress_phases[:phase_index]
        if len(prior_phases) != phase_index or any(
            not isinstance(item, dict) or item.get("state") != "ACCEPTED"
            for item in prior_phases
        ):
            raise LifecycleContextError("all predecessor Route A phases must be accepted by SCC")

        lifecycle_context = self.assemble(
            principal_id=principal_id,
            request_id=request_id,
            stage_id="DEFINICION",
            project_id=project_id,
            objective_id=objective_id,
            plan_id=plan_id,
            task_id=task_id,
            copilot_session_id=copilot_session_id,
            memory_query=memory_query,
            memory_limit=memory_limit,
        ).to_dict()
        plan_context = lifecycle_context.get("plan_revision")
        if (
            not isinstance(plan_context, dict)
            or plan_context.get("request_id") != request_id
        ):
            raise LifecycleContextError(
                "Project Director plan revision is not bound to the exact project/request intake"
            )
        phase_identity = canonical_route_a(int(target_phase_id[1:]))
        phase_identity_payload = {
            "phase_id": phase_identity.phase_id,
            "sequence_id": phase_identity.sequence_id,
            "route": phase_identity.route,
            "stage": phase_identity.stage,
            "generation": phase_identity.generation,
        }
        payload = {
            "contract": "scc.specification.context.v1",
            "schema_version": 1,
            "principal_id": principal_id,
            "project_id": project_id,
            "request_id": request_id,
            "route_id": "A",
            "route_phase_id": target_phase_id,
            "route_phase_name": phase_names[target_phase_id],
            "lifecycle_stage_id": "DEFINICION",
            "phase_identity": phase_identity_payload,
            "intake": intake["intake"],
            "intake_digest_sha256": intake["intake_digest_sha256"],
            "route_progress": progress,
            "lifecycle_context": lifecycle_context,
        }
        return SpecificationContextEnvelope(
            contract=payload["contract"],
            schema_version=payload["schema_version"],
            principal_id=principal_id,
            project_id=project_id,
            request_id=request_id,
            route_id="A",
            route_phase_id=target_phase_id,
            route_phase_name=phase_names[target_phase_id],
            lifecycle_stage_id="DEFINICION",
            phase_identity=phase_identity_payload,
            intake=intake["intake"],
            intake_digest_sha256=intake["intake_digest_sha256"],
            route_progress=progress,
            lifecycle_context=lifecycle_context,
            context_digest=self._digest(payload),
        )

    def assemble(
        self,
        *,
        principal_id: str,
        request_id: str,
        stage_id: str,
        project_id: str,
        objective_id: str,
        plan_id: str,
        task_id: str,
        copilot_session_id: str | None = None,
        memory_query: str | None = None,
        memory_limit: int = 20,
        route_context: dict[str, Any] | None = None,
        route_progress: dict[str, Any] | None = None,
    ) -> AssembledLifecycleContext:
        # principal_id is a trusted identity supplied by the API/authentication
        # boundary. It is not inferred from Copilot content.
        principal = self._required(principal_id, "principal_id")
        request = self._required(request_id, "request_id")
        project_key = self._required(project_id, "project_id")
        objective_key = self._required(objective_id, "objective_id")
        plan_key = self._required(plan_id, "plan_id")
        task_key = self._required(task_id, "task_id")
        stage = self._required(stage_id, "stage_id")
        try:
            require_lifecycle_stage_id(stage, "stage_id")
        except ValidationError as exc:
            raise LifecycleContextError("stage_id is not one of the nine canonical lifecycle stages") from exc
        route_id = route_phase_id = None
        enterprise_stage = None
        if route_context is not None:
            if not isinstance(route_context, dict) or set(route_context) != {
                "route_id", "route_phase_id", "enterprise_stage"
            }:
                raise LifecycleContextError("route_context must contain exactly route_id, route_phase_id and enterprise_stage")
            route_id = route_context["route_id"]
            route_phase_id = route_context["route_phase_id"]
            enterprise_stage = route_context["enterprise_stage"]
            expected_phases = {
                "A": "ESPECIFICACION_LINEA_BASE",
                "B": "ARQUITECTURA_PLAN_OBJETIVO",
                "C": "DESIGN_PACKAGE_BASELINE_INTEGRADA",
            }
            if (
                not isinstance(route_id, str)
                or not isinstance(route_phase_id, str)
                or isinstance(enterprise_stage, bool)
                or not isinstance(enterprise_stage, int)
                or route_id not in expected_phases
                or route_phase_id != expected_phases[route_id]
                or enterprise_stage != 8
            ):
                raise LifecycleContextError("route_context does not match the canonical stage-8 preparation mapping")
        if route_progress is not None:
            if not isinstance(route_progress, dict):
                raise LifecycleContextError("route_progress must be a mapping")
            claimed_progress_digest = route_progress.get("progress_digest")
            progress_payload = dict(route_progress)
            progress_payload.pop("progress_digest", None)
            if (
                not isinstance(claimed_progress_digest, str)
                or claimed_progress_digest != self._digest(progress_payload)
                or progress_payload.get("project_id") != project_key
                or progress_payload.get("request_id") != request
                or progress_payload.get("route_id") != route_id
            ):
                raise LifecycleContextError("route_progress digest or project/request/route scope is invalid")
            if not isinstance(progress_payload.get("phases"), list):
                raise LifecycleContextError("route_progress phases must be an array")
        if isinstance(memory_limit, bool) or not isinstance(memory_limit, int) or not 1 <= memory_limit <= 100:
            raise LifecycleContextError("memory_limit must be between 1 and 100")
        if memory_query is not None and (
            not isinstance(memory_query, str) or len(memory_query) > 500
        ):
            raise LifecycleContextError("memory_query must be a string of at most 500 characters")

        try:
            project = self.core.get_project(project_key)
            objective = self.director.get_objective(objective_key)
            plan = self.director.get_plan_revision(plan_key)
            task = self.core.get_task(task_key)
            planned_tasks = self.director.get_plan_tasks(plan_key)
        except Exception as exc:
            raise LifecycleContextError(f"authoritative SCC context could not be resolved: {exc}") from exc

        if project.status != "ACTIVE":
            raise LifecycleContextError("project is not active")
        if objective.status != "ACTIVE":
            raise LifecycleContextError("Project Director objective is not active")
        if objective.project_id != project_key or plan.project_id != project_key:
            raise LifecycleContextError("project, objective and plan revision must share project_id")
        if plan.objective_id != objective_key:
            raise LifecycleContextError("plan revision does not belong to the supplied objective")
        if plan.status != "PUBLISHED":
            raise LifecycleContextError("only an immutable PUBLISHED plan revision can enter preparation")
        if task.project_id != project_key:
            raise LifecycleContextError("current task does not belong to the supplied project")

        task_ids = {item.task_id for item in planned_tasks}
        if task_key not in task_ids:
            raise LifecycleContextError("current task is not a member of the exact published plan revision")

        session_id: str | None = None
        history: tuple[dict[str, str], ...] = ()
        if copilot_session_id is not None:
            session_id = self._required(copilot_session_id, "copilot_session_id")
            try:
                session = self.copilot_memory.get_session(
                    session_id=session_id, principal_id=principal,
                )
                if session.status != "ACTIVE":
                    raise LifecycleContextError("Copilot session is not active")
                if session.project_id != project_key:
                    raise LifecycleContextError("Copilot session is not bound to the supplied project")
                messages = self.copilot_memory.get_history(
                    session_id=session_id, principal_id=principal,
                )
                history = tuple(
                    {"role": item.role, "content": item.content}
                    for item in messages
                )
            except LifecycleContextError:
                raise
            except Exception as exc:
                raise LifecycleContextError(
                    "Copilot session is unavailable to this authenticated principal"
                ) from exc

        try:
            memories = self.project_memory.search_memory(
                project_id=project_key, query=memory_query, limit=memory_limit,
            )
        except Exception as exc:
            raise LifecycleContextError(f"project memory could not be resolved: {exc}") from exc

        project_data = {
            "project_id": project.project_id, "name": project.name,
            "description": project.description, "status": project.status,
            "created_at": project.created_at,
        }
        objective_data = {
            "objective_id": objective.objective_id, "project_id": objective.project_id,
            "title": objective.title, "description": objective.description,
            "status": objective.status, "created_at": objective.created_at,
        }
        plan_data = {
            "plan_id": plan.plan_id, "objective_id": plan.objective_id,
            "project_id": plan.project_id, "request_id": plan.request_id,
            "revision": plan.revision,
            "status": plan.status, "created_at": plan.created_at,
            "published_at": plan.published_at,
            "ordered_task_ids": list(plan.ordered_task_ids),
            "waves": [list(wave) for wave in plan.waves],
            "dependency_count": plan.dependency_count,
        }
        task_data = {
            "task_id": task.task_id, "project_id": task.project_id,
            "title": task.title, "description": task.description,
            "status": task.status.value, "priority": task.priority,
            "created_at": task.created_at,
        }
        plan_task_data = tuple({
            "task_id": item.task_id,
            "depends_on": list(item.depends_on),
            "priority": item.priority,
        } for item in planned_tasks)
        memory_data = tuple({
            "memory_id": item.memory_id, "project_id": item.project_id,
            "category": item.category, "content": item.content,
            "source_type": item.source_type, "source_ref": item.source_ref,
            "source_digest": item.source_digest,
            "supersedes_memory_id": item.supersedes_memory_id,
            "created_at": item.created_at,
        } for item in memories)

        payload = {
            "schema_version": self.SCHEMA_VERSION,
            "principal_id": principal,
            "request_id": request,
            "stage_id": stage,
            "route_id": route_id,
            "route_phase_id": route_phase_id,
            "enterprise_stage": enterprise_stage,
            "route_progress": route_progress,
            "project": project_data,
            "objective": objective_data,
            "plan_revision": plan_data,
            "plan_tasks": list(plan_task_data),
            "current_task": task_data,
            "project_memory": list(memory_data),
            "copilot_session_id": session_id,
            "copilot_history": list(history),
        }
        return AssembledLifecycleContext(
            schema_version=self.SCHEMA_VERSION,
            principal_id=principal,
            request_id=request,
            stage_id=stage,
            project=project_data,
            objective=objective_data,
            plan_revision=plan_data,
            plan_tasks=plan_task_data,
            current_task=task_data,
            project_memory=memory_data,
            copilot_session_id=session_id,
            copilot_history=history,
            context_digest=self._digest(payload),
            route_id=route_id,
            route_phase_id=route_phase_id,
            enterprise_stage=enterprise_stage,
            route_progress=route_progress,
        )
