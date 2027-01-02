from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.scaffold_new_project import create_project_structure


class ProjectScaffoldTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "repository"
        self.root.mkdir()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_creates_incomplete_scaffold_without_fake_e2e(self) -> None:
        project = create_project_structure("PRJ_VALID_001", self.root)

        self.assertTrue((project / "README.md").is_file())
        self.assertTrue((project / "pyproject.toml").is_file())
        self.assertTrue((project / "docs" / "SRS.md").is_file())
        self.assertTrue((project / "tests" / "README.md").is_file())
        self.assertFalse((project / "tests" / "test_e2e.py").exists())
        self.assertIn("pendiente de recepción", (project / "README.md").read_text())
        self.assertIn("SRS_TEMPLATE.md", (project / "docs" / "SRS.md").read_text())

    def test_rejects_traversal_and_noncanonical_ids(self) -> None:
        for project_id in ("../ESCAPE", "../../tmp", "lowercase", "A/B", ""):
            with self.subTest(project_id=project_id):
                with self.assertRaises(ValueError):
                    create_project_structure(project_id, self.root)

        self.assertFalse((Path(self.temp.name) / "ESCAPE").exists())

    def test_rejects_projects_symlink_outside_repository(self) -> None:
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.root / "projects").symlink_to(outside, target_is_directory=True)

        with self.assertRaises(ValueError):
            create_project_structure("PRJ_ESCAPE_001", self.root)

        self.assertEqual(list(outside.iterdir()), [])

    def test_rejects_existing_project(self) -> None:
        create_project_structure("PRJ_EXISTS_001", self.root)
        with self.assertRaises(FileExistsError):
            create_project_structure("PRJ_EXISTS_001", self.root)


if __name__ == "__main__":
    unittest.main()
