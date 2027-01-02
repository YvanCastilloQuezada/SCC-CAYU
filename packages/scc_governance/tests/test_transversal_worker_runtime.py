from __future__ import annotations

import unittest

from scc_core.errors import ValidationError
from scc_core.transversal_worker_runtime import build_worker_from_env


class TransversalWorkerRuntimeTests(unittest.TestCase):
    def test_requires_persistent_absolute_database(self):
        with self.assertRaisesRegex(ValidationError, "absolute persistent SQLite"):
            build_worker_from_env({"SCC_DATABASE_PATH": ":memory:"})

    def test_requires_worker_identity(self):
        with self.assertRaisesRegex(ValidationError, "SCC_TRANSVERSAL_WORKER_ID"):
            build_worker_from_env({"SCC_DATABASE_PATH": "/tmp/scc.sqlite3"})

    def test_requires_explicit_composition_factory(self):
        with self.assertRaisesRegex(ValidationError, "COMPOSITION_FACTORY"):
            build_worker_from_env({
                "SCC_DATABASE_PATH": "/tmp/scc.sqlite3",
                "SCC_TRANSVERSAL_WORKER_ID": "test-worker",
            })

    def test_rejects_nonexistent_composition_factory(self):
        with self.assertRaises((ModuleNotFoundError, ValidationError)):
            build_worker_from_env({
                "SCC_DATABASE_PATH": "/tmp/scc.sqlite3",
                "SCC_TRANSVERSAL_WORKER_ID": "test-worker",
                "SCC_TRANSVERSAL_COMPOSITION_FACTORY": "missing_module:build",
            })


if __name__ == "__main__":
    unittest.main()
