import json
import tempfile
import unittest
from pathlib import Path

from scripts.ecc_library_manager import digest, load_manifest, inventory


class EccLibraryManagerTests(unittest.TestCase):
    def test_digest_is_stable(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.txt"
            path.write_text("ECC", encoding="utf-8")
            self.assertEqual(digest(path), digest(path))

    def test_manifest_defaults_to_empty(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = load_manifest(Path(temp) / "missing.json")
            self.assertEqual(manifest, {"schema_version": 1, "managed_files": {}})

    def test_inventory_counts_skill_definitions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "skills" / "example").mkdir(parents=True)
            (root / "skills" / "example" / "SKILL.md").write_text("# Example", encoding="utf-8")
            result = inventory(root)
            self.assertEqual(result["scope"]["skill_definition_count"], 1)
            self.assertEqual(result["activation_policy"]["default"], "catalog_only")


if __name__ == "__main__":
    unittest.main()
