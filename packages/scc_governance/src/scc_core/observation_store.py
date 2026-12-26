"""Observations for progressive retrieval (adopted from claude-mem pattern)."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from .models import new_id, utc_now


@dataclass(frozen=True, slots=True)
class Observation:
    observation_id: str
    project_id: str
    agent_name: str
    step_id: str
    kind: str
    summary: str
    detail: str
    evidence_ref: str | None
    created_at: str


class ObservationStore:
    def __init__(self, database: str | Path) -> None:
        self.database = str(database)
        Path(self.database).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database, timeout=10.0, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=10000")
        return conn

    def _initialize(self) -> None:
        with closing(self._connect()) as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS observations (
                    observation_id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    agent_name TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    detail TEXT NOT NULL,
                    evidence_ref TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_obs_project ON observations(project_id, created_at);
                CREATE VIRTUAL TABLE IF NOT EXISTS observations_fts USING fts5(
                    observation_id UNINDEXED,
                    summary,
                    detail,
                    tokenize='porter unicode61'
                );
            """)

    def record(self, *, project_id: str, agent_name: str, step_id: str,
               kind: str, summary: str, detail: str, evidence_ref: str | None = None) -> Observation:
        obs = Observation(new_id("obs"), project_id, agent_name, step_id, kind,
                          summary[:500], detail[:4000], evidence_ref, utc_now())
        with closing(self._connect()) as conn:
            conn.execute(
                "INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?)",
                (obs.observation_id, obs.project_id, obs.agent_name, obs.step_id,
                 obs.kind, obs.summary, obs.detail, obs.evidence_ref, obs.created_at),
            )
            conn.execute(
                "INSERT INTO observations_fts(observation_id, summary, detail) VALUES(?,?,?)",
                (obs.observation_id, obs.summary, obs.detail),
            )
            conn.commit()
        return obs

    def search(self, query: str, *, project_id: str | None = None, limit: int = 10) -> list[dict]:
        with closing(self._connect()) as conn:
            params: list = [query]
            sql = """SELECT o.observation_id, o.summary, o.kind, o.agent_name, o.created_at
                     FROM observations o
                     JOIN observations_fts f ON f.observation_id = o.observation_id
                     WHERE observations_fts MATCH ?"""
            if project_id:
                sql += " AND o.project_id = ?"
                params.append(project_id)
            sql += " ORDER BY rank LIMIT ?"
            params.append(limit)
            rows = conn.execute(sql, tuple(params)).fetchall()
        return [dict(r) for r in rows]

    def detail(self, observation_id: str) -> dict | None:
        with closing(self._connect()) as conn:
            row = conn.execute(
                "SELECT * FROM observations WHERE observation_id=?", (observation_id,)
            ).fetchone()
        return dict(row) if row else None
