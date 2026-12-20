#!/usr/bin/env python3
from __future__ import annotations
import hmac, os, sys, traceback
from typing import Any
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from app import build_app
from opc_agents.scc_dispatch import SCCDispatchClient, SCCDispatchAPIError
from operations.opportunity_dispatch import SCCDispatchSubmissionError, submit_opportunity_evaluation

def main():
    cayu_app = build_app()
    fastapi_app = FastAPI()

    @fastapi_app.post("/app/internal/scc/opportunity-evaluations")
    async def submit_scc_opportunity(payload: dict[str, Any], request: Request) -> dict[str, str]:
        print("="*60, file=sys.stderr, flush=True)
        print(f"[HANDLER] Request received. Payload keys: {sorted(payload.keys())}", file=sys.stderr, flush=True)

        expected_token = os.environ.get("CAYU_SCC_DISPATCH_TOKEN", "").strip()
        supplied = request.headers.get("authorization", "")
        if not expected_token:
            raise HTTPException(status_code=503, detail="SCC dispatch endpoint is not configured")
        if not hmac.compare_digest(supplied, f"Bearer {expected_token}"):
            raise HTTPException(status_code=401, detail="unauthorized")

        allowed = {
            "project_id", "plan_id", "scc_task_id", "request_id",
            "authorization_ref", "dispatch_intent_ref", "request_digest",
            "dispatch_permit_id", "motor_id", "idea", "context",
        }
        if set(payload) != allowed:
            raise HTTPException(
                status_code=422,
                detail=f"invalid payload. Expected {sorted(allowed)}, got {sorted(payload)}",
            )

        try:
            client = SCCDispatchClient.from_environment()
            if not os.environ.get("SCC_WORKLOAD_PRINCIPAL_ID", "").strip():
                raise ValueError("SCC_WORKLOAD_PRINCIPAL_ID is required")
            print("[HANDLER] from_environment() OK", file=sys.stderr, flush=True)
        except (TypeError, ValueError) as exc:
            print(f"[HANDLER] from_environment() FAILED: {exc}", file=sys.stderr, flush=True)
            raise HTTPException(status_code=503, detail=f"SCC dispatch client config error: {exc}") from None

        try:
            task = await submit_opportunity_evaluation(
                cayu_app,
                request=payload,
                scc_dispatch_client=client,
                worker_id=os.environ.get("SCC_WORKLOAD_PRINCIPAL_ID", "").strip(),
            )
            print(f"[HANDLER] submit_opportunity_evaluation OK: task_id={task.id}", file=sys.stderr, flush=True)
        except SCCDispatchAPIError as exc:
            print(f"[HANDLER] SCCDispatchAPIError: {exc}", file=sys.stderr, flush=True)
            raise HTTPException(status_code=503, detail=f"SCC dispatch governance unavailable: {exc}") from None
        except SCCDispatchSubmissionError as exc:
            print(f"[HANDLER] SCCDispatchSubmissionError: {exc}", file=sys.stderr, flush=True)
            raise HTTPException(status_code=409, detail=str(exc)) from None
        except Exception as exc:
            print(f"[HANDLER] UNEXPECTED: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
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
        return {
            "task_id": task.id,
            "type": task.type,
            "status": getattr(task.status, "value", str(task.status)),
            "result": getattr(task, "result", None),
            "error": getattr(task, "error", None),
        }

    @fastapi_app.get("/debug/health")
    async def health():
        return {"status": "ok", "cayu_version": "0.28.0", "server": "run_cayu_http_server_v3"}

    host = os.environ.get("CAYU_HTTP_HOST", "127.0.0.1")
    port = int(os.environ.get("CAYU_HTTP_PORT", "8000"))
    print(f"CAYU HTTP listening on http://{host}:{port} (pid={os.getpid()})", flush=True)
    uvicorn.run(fastapi_app, host=host, port=port, log_level="info")

if __name__ == "__main__":
    main()
