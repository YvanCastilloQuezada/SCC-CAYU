#!/usr/bin/env python3
"""Read-only compatibility preflight for the native CAYU 0.28.0 seam.

This script imports and inspects public APIs only. It does not create an app,
register agents, open stores, start workers, make network requests or mutate files.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import inspect
import json


EXPECTED_VERSION = "0.28.0"


def main() -> None:
    report: dict[str, object] = {
        "expected_version": EXPECTED_VERSION,
        "status": "FAIL",
        "checks": {},
    }
    checks: dict[str, object] = {}

    try:
        installed_version = importlib.metadata.version("cayu")
        checks["installed_version"] = {
            "status": "PASS" if installed_version == EXPECTED_VERSION else "FAIL",
            "value": installed_version,
        }
    except importlib.metadata.PackageNotFoundError:
        installed_version = None
        checks["installed_version"] = {"status": "FAIL", "value": "package not installed"}

    required = {
        "CayuApp": ("cayu", "CayuApp"),
        "AgentSpec": ("cayu", "AgentSpec"),
        "TaskTypeSpec": ("cayu.tasks", "TaskTypeSpec"),
        "TaskCreate": ("cayu.tasks.creation", "TaskCreate"),
        "TaskQuery": ("cayu.tasks.queries", "TaskQuery"),
        "run_task_worker": ("cayu.tasks.worker", "run_task_worker"),
        "TaskHandlerOutcome": ("cayu.tasks.worker", "TaskHandlerOutcome"),
        "RunRequest": ("cayu.sessions.requests", "RunRequest"),
    }

    loaded: dict[str, object] = {}
    for symbol, (module_name, attribute) in required.items():
        try:
            module = importlib.import_module(module_name)
            value = getattr(module, attribute)
            loaded[symbol] = value
            checks[symbol] = {"status": "PASS", "module": module_name}
        except (ImportError, AttributeError) as error:
            checks[symbol] = {"status": "FAIL", "module": module_name, "error": str(error)}

    method_checks = {
        "CayuApp.register_agent": "register_agent",
        "CayuApp.register_task_type": "register_task_type",
        "CayuApp.create_task": "create_task",
    }
    app_class = loaded.get("CayuApp")
    for label, method_name in method_checks.items():
        method = getattr(app_class, method_name, None) if app_class is not None else None
        checks[label] = {
            "status": "PASS" if callable(method) else "FAIL",
            "signature": str(inspect.signature(method)) if callable(method) else None,
        }

    worker = loaded.get("run_task_worker")
    checks["run_task_worker.signature"] = {
        "status": "PASS" if callable(worker) else "FAIL",
        "signature": str(inspect.signature(worker)) if callable(worker) else None,
    }

    report["checks"] = checks
    passed = all(item.get("status") == "PASS" for item in checks.values())
    report["status"] = "PASS" if passed else "FAIL"
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
