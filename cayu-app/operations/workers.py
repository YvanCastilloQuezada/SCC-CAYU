"""Compatibility exports for CAYU's native task-worker entry points.

Both task families use the same CAYU TaskStore, lease and recovery machinery.
This module does not implement a second queue or worker runtime.
"""
from operations.opportunity_worker import run_opportunity_worker
from operations.specification_worker import run_specification_worker

__all__ = ["run_opportunity_worker", "run_specification_worker"]
