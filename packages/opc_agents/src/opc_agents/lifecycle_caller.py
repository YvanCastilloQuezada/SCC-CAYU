"""Autonomous lifecycle caller for SCC-CAYU.

This module observes the current state of a request and determines
the next pending specialist task, closing the loop from manual
execution to autonomous orchestration.

Architecture: This module is purely synchronous. It determines the
next task input, leaving the actual async dispatch to the CAYU layer.
"""
from __future__ import annotations

from typing import Any

from .specification_bundle_store import SpecificationBundleStore
from .specification_prompt_plan import SpecificationPromptPlan


class LifecycleCallerError(ValueError):
    """Raised when the lifecycle caller cannot advance the request."""


class LifecycleCaller:
    """Autonomous orchestrator that determines the next pending phase."""

    def __init__(self, bundle_store: SpecificationBundleStore):
        self.bundle_store = bundle_store

    def get_next_task_input(
        self,
        project_id: str,
        request_id: str,
        prompt_plan: SpecificationPromptPlan,
    ) -> dict[str, Any] | None:
        """Determine the next pending specialist task.
        
        Returns a dict with the task input if a pending task exists.
        Returns None if all planned phases are already completed.
        """
        if not prompt_plan.entries:
            raise LifecycleCallerError("Prompt plan has no entries to execute")

        # Get all bundles for this request (there may be multiple versions)
        bundles = self.bundle_store.list_for_request(project_id, request_id)
        
        # Collect all sections that have been covered across all bundles
        sections_covered = set()
        for bundle in bundles:
            if bundle is not None:
                sections_covered.update(
                    c.get("section") for c in bundle.contributions if isinstance(c, dict)
                )

        # Find the first entry that is not yet covered
        pending_entry = None
        for entry in prompt_plan.entries:
            if entry.section_id not in sections_covered:
                pending_entry = entry
                break

        if pending_entry is None:
            return None  # All sections are completed

        # Prepare task input for the async dispatcher in CAYU
        return {
            "project_id": project_id,
            "request_id": request_id,
            "route": prompt_plan.route,
            "section_id": pending_entry.section_id,
            "agent_id": pending_entry.agent_id,
            "prompt_manifest": pending_entry.manifest.to_dict() if hasattr(pending_entry.manifest, 'to_dict') else pending_entry.manifest,
            "assignment": pending_entry.assignment.to_dict() if hasattr(pending_entry.assignment, 'to_dict') else pending_entry.assignment,
        }
