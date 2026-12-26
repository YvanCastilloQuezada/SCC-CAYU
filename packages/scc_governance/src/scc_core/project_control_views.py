"""Canonical read models for Project Director WBS, Kanban, dependencies and control dashboards.

All views are projections over SCC's existing plan, task, schedule and record stores.
They never mutate task state, authorize work, or dispatch to CAYU.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from typing import Any

from .errors import ConflictError, NotFoundError, ValidationError
from .models import TaskStatus
from .project_director import ProjectDirectorStore
from .project_director_contracts import CriticalPathTask, calculate_critical_path
from .project_director_records import ProjectDirectorRecordStore
from .project_schedule import ProjectScheduleStore
from .store import SQLiteStore


class ProjectControlViewService:
    """Read-only WBS/Kanban/dependency/resource/risk/executive projections."""

    def __init__(
        self, database: str | Path, *, director: ProjectDirectorStore | None = None,
        store: SQLiteStore | None = None, schedules: ProjectScheduleStore | None = None,
        records: ProjectDirectorRecordStore | None = None,
    ):
        self.database = str(database)
        self.director = director or ProjectDirectorStore(database)
        self.store = store or SQLiteStore(database)
        self.schedules = schedules or ProjectScheduleStore(database)
        self.records = records or ProjectDirectorRecordStore(database)
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS plan_task_wbs (
                    plan_id TEXT NOT NULL REFERENCES plan_revisions(plan_id),
                    task_id TEXT NOT NULL REFERENCES tasks(task_id),
                    wbs_code TEXT NOT NULL,
                    parent_task_id TEXT,
                    work_package INTEGER NOT NULL DEFAULT 0 CHECK(work_package IN (0,1)),
                    PRIMARY KEY(plan_id,task_id),
                    UNIQUE(plan_id,wbs_code),
                    FOREIGN KEY(plan_id,parent_task_id)
                        REFERENCES plan_task_wbs(plan_id,task_id),
                    CHECK(parent_task_id IS NULL OR parent_task_id <> task_id)
                );
                CREATE INDEX IF NOT EXISTS idx_plan_task_wbs_parent
                    ON plan_task_wbs(plan_id,parent_task_id,wbs_code);
                CREATE TRIGGER IF NOT EXISTS published_wbs_no_insert
                BEFORE INSERT ON plan_task_wbs
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=NEW.plan_id)='PUBLISHED'
                BEGIN SELECT RAISE(ABORT,'published WBS is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS published_wbs_no_update
                BEFORE UPDATE ON plan_task_wbs
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=OLD.plan_id)='PUBLISHED'
                BEGIN SELECT RAISE(ABORT,'published WBS is immutable'); END;
                CREATE TRIGGER IF NOT EXISTS published_wbs_no_delete
                BEFORE DELETE ON plan_task_wbs
                WHEN (SELECT status FROM plan_revisions WHERE plan_id=OLD.plan_id)='PUBLISHED'
                BEGIN SELECT RAISE(ABORT,'published WBS is immutable'); END;
            """)

    def _connect(self):
        conn = sqlite3.connect(self.database, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        return conn

    def define_wbs(self, plan_id: str, entries: tuple[dict[str, Any], ...]) -> dict[str, Any]:
        """Define exact task hierarchy on a DRAFT plan; published structures are immutable."""
        plan = self.director.get_plan_revision(plan_id)
        if plan.status != "DRAFT":
            raise ConflictError("WBS can only be defined while the plan revision is DRAFT")
        if not isinstance(entries, tuple) or not entries:
            raise ValidationError("entries must be a non-empty tuple")
        task_ids = set(plan.ordered_task_ids)
        normalized: dict[str, tuple[str, str | None, bool]] = {}
        codes: set[str] = set()
        for item in entries:
            if not isinstance(item, dict):
                raise ValidationError("each WBS entry must be an object")
            task_id, code = item.get("task_id"), item.get("wbs_code")
            parent = item.get("parent_task_id")
            package = item.get("work_package", False)
            if not isinstance(task_id, str) or task_id not in task_ids:
                raise ValidationError("WBS task_id must belong to the plan")
            if not isinstance(code, str) or not code.strip() or len(code) > 64:
                raise ValidationError("wbs_code must be a non-empty string of at most 64 chars")
            if parent is not None and (not isinstance(parent, str) or parent not in task_ids):
                raise ValidationError("parent_task_id must belong to the plan")
            if type(package) is not bool:
                raise ValidationError("work_package must be boolean")
            if task_id in normalized or code in codes:
                raise ValidationError("WBS task IDs and codes must be unique")
            if parent == task_id:
                raise ValidationError("WBS task cannot be its own parent")
            normalized[task_id] = (code.strip(), parent, package)
            codes.add(code)
        if set(normalized) != task_ids:
            raise ValidationError("WBS must define every plan task exactly once")
        for task_id, (_, parent, _) in normalized.items():
            if parent is not None and parent not in normalized:
                raise ValidationError("WBS parent must be defined in the same structure")
            visited = {task_id}
            cursor = parent
            while cursor is not None:
                if cursor in visited:
                    raise ValidationError("WBS hierarchy contains a cycle")
                visited.add(cursor)
                cursor = normalized[cursor][1]
        with closing(self._connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute(
                "SELECT COUNT(*) AS n FROM plan_task_wbs WHERE plan_id=?", (plan_id,)
            ).fetchone()["n"]
            if existing:
                raise ConflictError("WBS already exists for this plan revision")
            def depth(task_id: str) -> int:
                level, parent = 0, normalized[task_id][1]
                while parent is not None:
                    level += 1
                    parent = normalized[parent][1]
                return level
            for task_id in sorted(normalized, key=lambda key: (depth(key), normalized[key][0])):
                code, parent, package = normalized[task_id]
                conn.execute(
                    "INSERT INTO plan_task_wbs(plan_id,task_id,wbs_code,parent_task_id,work_package) VALUES(?,?,?,?,?)",
                    (plan_id, task_id, code, parent, int(package)),
                )
            conn.commit()
        return self.wbs(plan_id)

    def wbs(self, plan_id: str) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        tasks = {}
        for task_id in plan.ordered_task_ids:
            task = self.store.get_task(task_id)
            if task.project_id != plan.project_id:
                raise NotFoundError("plan task is outside the canonical SCC project scope")
            tasks[task_id] = task
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM plan_task_wbs WHERE plan_id=? ORDER BY wbs_code,task_id",
                (plan_id,),
            ).fetchall()
        structure = {r["task_id"]: r for r in rows}
        children: dict[str | None, list[str]] = defaultdict(list)
        for row in rows:
            children[row["parent_task_id"]].append(row["task_id"])
        def build(task_id: str) -> dict[str, Any]:
            row = structure[task_id]
            task = tasks[task_id]
            return {
                "task_id": task_id, "wbs_code": row["wbs_code"],
                "title": task.title, "description": task.description,
                "work_package": bool(row["work_package"]),
                "children": [build(child) for child in children.get(task_id, [])],
            }
        roots = [build(task_id) for task_id in children.get(None, [])]
        return {
            "project_id": plan.project_id, "plan_id": plan_id,
            "hierarchy_defined": bool(rows), "items": roots,
            "unmapped_task_ids": sorted(set(plan.ordered_task_ids) - set(structure)),
        }

    def kanban(self, plan_id: str) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        tasks = {}
        for task_id in plan.ordered_task_ids:
            task = self.store.get_task(task_id)
            if task.project_id != plan.project_id:
                raise NotFoundError("plan task is outside the canonical SCC project scope")
            tasks[task_id] = task
        columns: dict[str, list[dict[str, Any]]] = {
            status.value: [] for status in TaskStatus
        }
        for task_id in plan.ordered_task_ids:
            task = tasks[task_id]
            columns[task.status.value].append({
                "task_id": task_id, "title": task.title, "description": task.description,
                "priority": task.priority, "status": task.status.value,
            })
        return {"project_id": plan.project_id, "plan_id": plan_id,
                "read_only": True, "columns": columns,
                "counts": {key: len(value) for key, value in columns.items()}}

    def dependency_network(self, plan_id: str) -> dict[str, Any]:
        plan = self.director.get_plan_revision(plan_id)
        planned = self.director.get_plan_tasks(plan_id)
        nodes = [{"task_id": x.task_id, "priority": x.priority} for x in planned]
        edges = [{"from": parent, "to": x.task_id}
                 for x in planned for parent in x.depends_on]
        schedule = self.schedules.latest_published(plan.project_id, plan_id)
        durations = {x.task_id: x.planned_duration_minutes for x in schedule.entries} if schedule else {}
        critical = None
        if len(durations) == len(planned) and planned:
            result = calculate_critical_path(tuple(
                CriticalPathTask(x.task_id, durations[x.task_id], x.depends_on)
                for x in planned
            ))
            critical = {
                "project_duration_minutes": result.project_duration_minutes,
                "critical_task_ids": list(result.critical_task_ids),
                "total_float_minutes": result.total_float_minutes,
            }
        return {"project_id": plan.project_id, "plan_id": plan_id,
                "nodes": nodes, "edges": edges, "critical_path": critical,
                "critical_path_status": "CALCULATED" if critical else "DURATION_DATA_INCOMPLETE"}

    def resource_capacity(self, project_id: str, plan_id: str | None = None) -> dict[str, Any]:
        records = self.records.list_records(project_id=project_id, plan_id=plan_id, limit=500)
        demands = [r for r in records if r["record_type"] == "RESOURCE_DEMAND"]
        capacities = [r for r in records if r["record_type"] == "RESOURCE_CAPACITY"]
        cap_by_id: dict[str, dict[str, Any]] = {}
        for record in capacities:
            payload = record["payload"]
            resource_id = payload.get("resource_id")
            # list_records is newest-first; retain the latest declared capacity.
            if isinstance(resource_id, str) and resource_id and resource_id not in cap_by_id:
                cap_by_id[resource_id] = {**payload, "record_id": record["record_id"]}
        totals: dict[str, float] = defaultdict(float)
        task_refs: dict[str, list[str]] = defaultdict(list)
        units: dict[str, str] = {}
        windows: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
        demand_counts: dict[str, int] = defaultdict(int)
        window_counts: dict[str, int] = defaultdict(int)
        invalid_window_resources: set[str] = set()
        demand_units: dict[str, set[str]] = defaultdict(set)
        for record in demands:
            payload = record["payload"]
            resource_id = payload.get("resource_id")
            amount, unit = payload.get("units"), payload.get("unit_name")
            if (not isinstance(resource_id, str) or not resource_id
                or not isinstance(amount, (int, float)) or isinstance(amount, bool)
                or amount < 0):
                continue
            totals[resource_id] += float(amount)
            demand_counts[resource_id] += 1
            task_refs[resource_id].append(str(payload.get("task_id", "")))
            if isinstance(unit, str) and unit.strip():
                demand_units[resource_id].add(unit.strip())
            start, finish = payload.get("window_start_at"), payload.get("window_finish_at")
            if start is None and finish is None:
                continue
            try:
                start_dt = datetime.fromisoformat(str(start).replace("Z", "+00:00"))
                finish_dt = datetime.fromisoformat(str(finish).replace("Z", "+00:00"))
                if (start_dt.tzinfo is None or finish_dt.tzinfo is None
                    or finish_dt <= start_dt):
                    raise ValueError
                # Normalize to UTC instants before sorting interval boundaries.
                # Lexicographic ordering of ISO strings with different offsets is unsafe.
                start_utc = start_dt.astimezone(timezone.utc).timestamp()
                finish_utc = finish_dt.astimezone(timezone.utc).timestamp()
                windows[resource_id].append((start_utc, finish_utc, float(amount)))
                window_counts[resource_id] += 1
            except (TypeError, ValueError):
                invalid_window_resources.add(resource_id)
        rows = []
        for resource_id in sorted(set(totals) | set(cap_by_id)):
            capacity = cap_by_id.get(resource_id, {})
            raw_available = capacity.get("available_units")
            available = (float(raw_available) if isinstance(raw_available, (int, float))
                         and not isinstance(raw_available, bool) and raw_available >= 0 else None)
            demand = totals.get(resource_id, 0.0)
            intervals = windows.get(resource_id, [])
            peak_demand = None
            if (intervals and resource_id not in invalid_window_resources
                and window_counts[resource_id] == demand_counts[resource_id]):
                points = []
                for start, finish, amount in intervals:
                    points.append((start, 1, amount))
                    points.append((finish, 0, -amount))
                current = peak = 0.0
                for _, is_start, delta in sorted(points, key=lambda point: (point[0], point[1])):
                    current += delta
                    peak = max(peak, current)
                peak_demand = peak
            measured_demand = peak_demand if peak_demand is not None else demand
            capacity_unit = capacity.get("unit_name")
            declared_units = demand_units.get(resource_id, set())
            unit_mismatch = (
                len(declared_units) > 1
                or (declared_units and isinstance(capacity_unit, str)
                    and capacity_unit.strip() and capacity_unit.strip() not in declared_units)
            )
            if unit_mismatch:
                status = "UNIT_MISMATCH"
            elif available is None:
                status = "CAPACITY_UNKNOWN"
            elif peak_demand is None and demand:
                status = "WINDOW_DATA_INCOMPLETE"
            elif available == 0:
                status = "NO_CAPACITY" if measured_demand else "ZERO_DEMAND"
            else:
                status = "OVER_CAPACITY" if measured_demand > available else "WITHIN_CAPACITY"
            rows.append({
                "resource_id": resource_id, "unit_name": (next(iter(declared_units)) if len(declared_units) == 1 else capacity_unit),
                "total_demand_units": demand, "peak_concurrent_demand_units": peak_demand,
                "available_units": available,
                "utilization_ratio": measured_demand / available if available and available > 0 else None,
                "status": status, "task_ids": sorted(set(filter(None, task_refs.get(resource_id, [])))),
                "capacity_record_id": capacity.get("record_id"),
                "unit_status": "MISMATCH" if unit_mismatch else "CONSISTENT",
                "window_data_status": "INVALID" if resource_id in invalid_window_resources
                                      else "COMPLETE" if peak_demand is not None
                                      else "MISSING",
            })
        return {"project_id": project_id, "plan_id": plan_id, "resources": rows}

    def risk_register(self, project_id: str, plan_id: str | None = None) -> dict[str, Any]:
        records = self.records.list_records(project_id=project_id, plan_id=plan_id, record_type="RISK", limit=500)
        risks = []
        for item in records:
            p = item["payload"]
            probability, impact = p.get("probability"), p.get("impact")
            score = probability * impact if type(probability) is int and type(impact) is int and 1 <= probability <= 5 and 1 <= impact <= 5 else None
            risks.append({**item, "score": score,
                          "level": ("CRITICAL" if score and score >= 20 else
                                    "HIGH" if score and score >= 12 else
                                    "MEDIUM" if score and score >= 6 else
                                    "LOW" if score else "UNRATED")})
        return {"project_id": project_id, "plan_id": plan_id, "risks": risks,
                "summary": {"total": len(risks),
                            "open": sum(x["status"] == "OPEN" for x in risks),
                            "critical": sum(x["level"] == "CRITICAL" for x in risks),
                            "high": sum(x["level"] == "HIGH" for x in risks)}}

    def executive_dashboard(self, project_id: str) -> dict[str, Any]:
        objectives = self.director.list_objectives(project_id, limit=500)
        plans = []
        totals = defaultdict(int)
        for objective in objectives:
            revisions = self.director.list_plan_revisions(objective.objective_id, limit=500)
            plan = next((item for item in revisions if item.status == "PUBLISHED"), None)
            if plan is None:
                continue
            board = self.kanban(plan.plan_id)
            counts = board["counts"]
            records = self.records.list_records(project_id=project_id, plan_id=plan.plan_id, limit=500)
            row = {"objective_id": objective.objective_id, "plan_id": plan.plan_id,
                   "revision": plan.revision, "task_count": len(plan.ordered_task_ids),
                   "status_counts": counts,
                   "risk_count": sum(x["record_type"] == "RISK" for x in records),
                   "open_risk_count": sum(x["record_type"] == "RISK" and x["status"] == "OPEN" for x in records)}
            plans.append(row)
            totals["plans"] += 1
            totals["tasks"] += row["task_count"]
            totals["risks"] += row["risk_count"]
            totals["open_risks"] += row["open_risk_count"]
            for status, count in counts.items():
                totals["tasks_" + status.lower()] += count
        return {"project_id": project_id, "plans": plans, "indicators": dict(totals),
                "source": "canonical_scc_project_director_and_task_stores",
                "limitations": ["Portfolio values reflect published plan revisions and canonical task states.",
                                "No execution actuals or forecast are inferred without verified evidence."]}
