"""Compatibility shim required by the CAYU scaffold layout.

The only opportunity worker implementation lives in operations.opportunity_worker.
This module deliberately contains no queue, dispatch, authorization or worker logic.
"""
from operations.opportunity_worker import run_opportunity_worker

__all__ = ["run_opportunity_worker"]
