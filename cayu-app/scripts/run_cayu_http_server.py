#!/usr/bin/env python3
"""Minimal HTTP server for CAYU in Phase D."""
from __future__ import annotations
import hmac
import sys
import os
from typing import Any
from uuid import uuid4
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from app import build_app
from opc_agents.scc_dispatch import SCCDispatchClient, SCCDispatchAPIError
from operations.opportunity_dispatch import (
    SCCDispatchSubmissionError,
    submit_opportunity_evaluation,
)

def main():
    cayu_app = build_app()
    fastapi_app = FastAPI()

    @fastapi_app.post("/app/internal/scc/opportunity-evaluations")
    async def submit_scc_opportunity(payload: dict[str, Any], request: Request) -> dict[str, str]:
        expected_token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
        supplied = request.headers.get("authorization", "")
        if not expected_token:
            raise HTTPException(status_code=503, detail="SCC dispatch endpoint is not configured")
        if not hmac.compare_digest(supplied, f"Bearer {expected_token}"):
            raise HTTPException(status_code=401, detail="unauthorized")
        
        allowed = {
            "project_id", "plan_id", "scc_task_id", "request_id",
            "authorization_ref", "dispatch_intent_ref", "request_digest",
            "idea", "context",
        }
        if set(payload) != allowed:
            raise HTTPException(status_code=422, detail="invalid opportunity dispatch payload")
            
        try:
            client = SCCDispatchClient.from_environment()
            print(f"[HANDLER] from_environment OK: {client}", file=sys.stderr, flush=True)
        except (TypeError, ValueError) as exc:
            print(f"[HANDLER] from_environment FAILED: {type(exc).__name__}: {exc}",
                  file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise HTTPException(status_code=503,
                detail=f"SCC dispatch client is not configured correctly: {exc}") from None
        except Exception as exc:
            print(f"[HANDLER] from_environment UNEXPECTED: {type(exc).__name__}: {exc}",
                  file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise HTTPException(status_code=503,
                detail=f"SCC dispatch client unexpected error: {exc}") from None

        print(f"[HANDLER] Calling submit_opportunity_evaluation with payload keys: {sorted(payload.keys())}",
              file=sys.stderr, flush=True)
        try:
            task = await submit_opportunity_evaluation(
                cayu_app, request=payload, scc_dispatch_client=client,
                worker_id=f"cayu-scc-dispatch:{uuid4().hex}",
            )
            print(f"[HANDLER] submit_opportunity_evaluation OK: task_id={task.id}",
                  file=sys.stderr, flush=True)
        except SCCDispatchAPIError as exc:
            print(f"[HANDLER] SCCDispatchAPIError: {exc}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise HTTPException(status_code=503,
                detail=f"SCC dispatch governance is unavailable: {exc}") from None
        except SCCDispatchSubmissionError as exc:
            print(f"[HANDLER] SCCDispatchSubmissionError: {exc}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise HTTPException(status_code=409, detail=str(exc)) from None
        except (TypeError, ValueError) as exc:
            print(f"[HANDLER] TypeError/ValueError: {exc}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise HTTPException(status_code=422, detail=f"invalid opportunity dispatch request: {exc}") from None
        except Exception as exc:
            print(f"[HANDLER] UNEXPECTED: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
            import traceback
            traceback.print_exc(file=sys.stderr)
            raise HTTPException(status_code=500, detail=f"internal error: {exc}") from None

        return {
            "task_id": task.id,
            "task_type": task.type,
            "dispatch_intent_ref": payload["dispatch_intent_ref"],
            "status": "SUBMITTED",
        }

    @fastapi_app.get("/debug/tasks/{task_id}")
    async def debug_task(task_id: str):
        task = await cayu_app.task_store.load_task(task_id)
        if task is None:
            return {"error": "not found", "task_id": task_id}
        status = getattr(task.status, "value", str(task.status))
        return {
            "task_id": task.id,
            "type": task.type,
            "status": status,
            "result": getattr(task, "result", None),
            "error": getattr(task, "error", None),
        }

    @fastapi_app.get("/debug/health")
    async def health():
        return {"status": "ok", "cayu_version": "0.28.0", "server": "run_cayu_http_server_v3"}

    host = os.environ.get("CAYU_HTTP_HOST", "127.0.0.1")
    port = int(os.environ.get("CAYU_HTTP_PORT", "8000"))
    print(f"CAYU HTTP listening on http://{host}:{port} (pid={os.getpid()})", flush=True)
    print(f"SCC_API_BASE_URL={os.environ.get('SCC_API_BASE_URL', '<unset>')}", flush=True)
    print(f"SCC_API_BEARER_TOKEN={'<set>' if os.environ.get('SCC_API_BEARER_TOKEN') else '<unset>'}", flush=True)
    print(f"CAYU_SCC_DISPATCH_TOKEN={'<set>' if os.environ.get('CAYU_SCC_DISPATCH_TOKEN') else '<unset>'}", flush=True)
    uvicorn.run(fastapi_app, host=host, port=port, log_level="info")

if __name__ == "__main__":
    main()
