"""Independent-process entrypoints for the SCC-CAYU E2E harness.

These entrypoints deliberately build the same CAYU application in each process.
The HTTP server and native worker therefore open the same file-backed SQLite
stores and ArtifactStore directory, while never sharing Python objects.
"""
from __future__ import annotations

import argparse
import asyncio
import signal
from pathlib import Path
from typing import Any


def _build_app():
    from e2e_support.runtime import build_app
    return build_app()


def serve_cayu(*, host: str, port: int) -> None:
    """Run the real CAYU ASGI server and mount the SCC machine router."""
    import uvicorn
    from cayu.server import ServerConfig, create_server
    from integrations.http import build_router

    app = _build_app()
    server = create_server(app, config=ServerConfig.local_development())
    router = build_router(app, development=True, auth=None)
    server.include_router(router)
    uvicorn.run(server, host=host, port=port, lifespan="on", log_level="warning")


async def run_native_worker() -> None:
    """Run the native opportunity worker in its own OS process."""
    from e2e_support.runtime import run_worker

    app = _build_app()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(signum, stop.set)
        except NotImplementedError:
            pass
    try:
        await run_worker(app, stop)
    finally:
        close = getattr(app, "close", None)
        if callable(close):
            result: Any = close()
            if asyncio.iscoroutine(result):
                await result

async def run_native_specification_worker() -> None:
    """Run the native specification worker in its own OS process."""
    import os
    from operations.specification_worker import _run_specification_worker

    app = _build_app()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(signum, stop.set)
        except NotImplementedError:
            pass
    marker_value = os.environ.get("SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE", "").strip()
    if not marker_value:
        raise RuntimeError("SCC_CAYU_E2E_SPECIFICATION_WORKER_READY_FILE is required")
    marker = Path(marker_value).expanduser().resolve()
    marker.parent.mkdir(parents=True, exist_ok=True)
    def preflight(current_app) -> None:
        if current_app.task_store is None:
            raise RuntimeError("specification worker task store is unavailable")
        registered = set(current_app.list_agents())
        required = {"sdlc.business_analyst", "sdlc.solution_architect"}
        missing = required - registered
        if missing:
            raise RuntimeError(
                "specification worker E2E agents are not registered: "
                + ", ".join(sorted(missing))
            )
        marker.write_text("ready\n", encoding="utf-8")

    try:
        await _run_specification_worker(app, stop, runtime_preflight=preflight)
    finally:
        close = getattr(app, "close", None)
        if callable(close):
            result: Any = close()
            if asyncio.iscoroutine(result):
                await result



async def run_native_specification_verification_worker() -> None:
    """Run the native verification worker with process-trusted probe configuration."""
    import os
    from operations.specification_verification_worker import (
        _run_specification_verification_worker,
    )
    from opc_agents.specification_test_cases import (
        build_service_contract_runner_registry_from_environment,
    )

    app = _build_app()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(signum, stop.set)
        except NotImplementedError:
            pass
    marker_value = os.environ.get(
        "SCC_CAYU_E2E_SPECIFICATION_VERIFICATION_WORKER_READY_FILE", ""
    ).strip()
    if not marker_value:
        raise RuntimeError(
            "SCC_CAYU_E2E_SPECIFICATION_VERIFICATION_WORKER_READY_FILE is required"
        )
    marker = Path(marker_value).expanduser().resolve()
    marker.parent.mkdir(parents=True, exist_ok=True)
    try:
        if app.task_store is None:
            raise RuntimeError("verification worker task store is unavailable")
        # Runner definitions are loaded only from the worker process environment;
        # task input can select an ID but cannot supply URL, method or probe data.
        registry = build_service_contract_runner_registry_from_environment()
        if not registry.runner_ids():
            raise RuntimeError("verification worker has no trusted runners")
        marker.write_text("ready\\n", encoding="utf-8")
        await _run_specification_verification_worker(app, stop, registry=registry)
    finally:
        close = getattr(app, "close", None)
        if callable(close):
            result: Any = close()
            if asyncio.iscoroutine(result):
                await result


def serve_scc(*, host: str, port: int) -> None:
    """Run the actual SCC WSGI deployment against its configured SQLite file."""
    from socketserver import ThreadingMixIn
    from wsgiref.simple_server import WSGIServer, make_server
    from scc_core.server import create_deployment_app

    class ThreadingWSGIServer(ThreadingMixIn, WSGIServer):
        # SCC dispatch synchronously calls CAYU, which calls back into SCC for
        # worker lifecycle transitions. A single-threaded WSGI server deadlocks
        # that legitimate nested request cycle.
        daemon_threads = True

    application = create_deployment_app()
    with make_server(host, port, application, server_class=ThreadingWSGIServer) as server:
        server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description="SCC-CAYU E2E process entrypoint")
    parser.add_argument("role", choices=("scc-http", "cayu-http", "cayu-worker", "cayu-specification-worker", "cayu-specification-verification-worker"))
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if args.role == "scc-http":
        serve_scc(host=args.host, port=args.port)
    elif args.role == "cayu-http":
        serve_cayu(host=args.host, port=args.port)
    elif args.role == "cayu-worker":
        asyncio.run(run_native_worker())
    elif args.role == "cayu-specification-worker":
        asyncio.run(run_native_specification_worker())
    else:
        asyncio.run(run_native_specification_verification_worker())


if __name__ == "__main__":
    main()
