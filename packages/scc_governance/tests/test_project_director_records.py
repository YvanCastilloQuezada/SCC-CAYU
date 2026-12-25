from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scc_core.errors import ValidationError
from scc_core.project_director_records import ProjectDirectorRecordStore
from scc_core.store import SQLiteStore


class ProjectDirectorRecordStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "scc.sqlite3"
        self.store = SQLiteStore(self.db)
        self.project = self.store.create_project("Records")
        self.records = ProjectDirectorRecordStore(self.db)

    def tearDown(self):
        self.temp.cleanup()

    def test_append_and_list_evidence_backed_recommendation(self):
        record = self.records.append(
            project_id=self.project.project_id,
            record_type="RECOMMENDATION",
            payload={
                "problem": "Critical dependency blocks delivery",
                "proposed_action": "Separate independent work",
                "confidence": 0.85,
                "alternatives": ["Keep sequence", "Parallelize"],
            },
            evidence_refs=("audit:dependency-1",),
        )
        rows = self.records.list_records(project_id=self.project.project_id)
        self.assertEqual(rows[0]["record_id"], record["record_id"])
        self.assertEqual(rows[0]["record_type"], "RECOMMENDATION")
        self.assertEqual(rows[0]["evidence_refs"], ["audit:dependency-1"])

    def test_recommendation_requires_evidence_and_valid_confidence(self):
        with self.assertRaises(ValidationError):
            self.records.append(
                project_id=self.project.project_id,
                record_type="RECOMMENDATION",
                payload={"problem": "Issue", "proposed_action": "Fix", "confidence": 0.7},
            )
        with self.assertRaises(ValidationError):
            self.records.append(
                project_id=self.project.project_id,
                record_type="RECOMMENDATION",
                payload={"problem": "Issue", "proposed_action": "Fix", "confidence": 1.5},
                evidence_refs=("evidence:1",),
            )

    def test_records_are_append_only_and_new_versions_supersede(self):
        first = self.records.append(
            project_id=self.project.project_id, record_type="RISK",
            payload={"title": "API uncertainty", "probability": 4, "impact": 5},
        )
        second = self.records.append(
            project_id=self.project.project_id, record_type="RISK",
            payload={"title": "API uncertainty resolved", "probability": 2, "impact": 2},
            supersedes_record_id=first["record_id"],
        )
        self.assertEqual(second["record_version"], 2)
        self.assertEqual(second["supersedes_record_id"], first["record_id"])
        with self.records._connect() as conn:
            with self.assertRaises(Exception):
                conn.execute(
                    "UPDATE project_director_records SET status='CLOSED' WHERE record_id=?",
                    (first["record_id"],),
                )


    def test_list_records_supports_stable_offset_pagination(self):
        created = []
        for index in range(3):
            created.append(self.records.append(
                project_id=self.project.project_id,
                record_type="LESSON",
                payload={"lesson": f"lesson-{index}"},
            ))
        first_page = self.records.list_records(
            project_id=self.project.project_id, record_type="LESSON",
            limit=2, offset=0,
        )
        second_page = self.records.list_records(
            project_id=self.project.project_id, record_type="LESSON",
            limit=2, offset=2,
        )
        self.assertEqual(len(first_page), 2)
        self.assertEqual(len(second_page), 1)
        self.assertEqual(
            {row["record_id"] for row in first_page + second_page},
            {row["record_id"] for row in created},
        )
        with self.assertRaises(ValidationError):
            self.records.list_records(
                project_id=self.project.project_id, offset=-1,
            )

    def test_keyset_cursor_does_not_skip_records_when_new_head_record_arrives(self):
        created = []
        for index in range(3):
            created.append(self.records.append(
                project_id=self.project.project_id,
                record_type="LESSON",
                payload={"lesson": f"lesson-{index}"},
            ))
        first_page = self.records.list_records(
            project_id=self.project.project_id, record_type="LESSON", limit=2,
        )
        self.assertEqual(len(first_page), 2)
        # A concurrent insert at the head must not shift the next page.
        self.records.append(
            project_id=self.project.project_id, record_type="LESSON",
            payload={"lesson": "concurrent-new-head"},
        )
        last = first_page[-1]
        second_page = self.records.list_records(
            project_id=self.project.project_id, record_type="LESSON", limit=2,
            after_created_at=last["created_at"], after_record_id=last["record_id"],
        )
        self.assertEqual(
            {row["record_id"] for row in first_page + second_page},
            {row["record_id"] for row in created},
        )
        self.assertFalse(
            {row["record_id"] for row in first_page}
            & {row["record_id"] for row in second_page}
        )

    def test_keyset_cursor_requires_both_cursor_fields(self):
        with self.assertRaises(ValidationError):
            self.records.list_records(
                project_id=self.project.project_id, after_created_at="2026-12-25T00:00:00Z",
            )

    def test_project_scope_is_enforced_for_plan_binding(self):
        with self.assertRaises(ValidationError):
            self.records.append(
                project_id=self.project.project_id, plan_id="pln-other",
                record_type="RISK", payload={"title": "Risk"},
            )


if __name__ == "__main__":
    unittest.main()
