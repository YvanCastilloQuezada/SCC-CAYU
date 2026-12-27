"""Lifecycle and HTTP helpers for the three-process SCC-CAYU E2E harness.

This module owns process startup/health/teardown only. It does not seed or
manufacture governance evidence and does not replace SCC, CAYU HTTP, the native
worker, SQLite task persistence, or ArtifactStore with test doubles.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


class E2EProcessError(RuntimeError):
    """An independent E2E service failed to start or respond."""


def reserve_local_port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return int(listener.getsockname()[1])


def wait_for_http(url: str, process: subprocess.Popen[Any], *, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    last_error: BaseException | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            stderr = ""
            if process.stderr is not None:
                try:
                    stderr = process.stderr.read()[-4000:]
                except (OSError, ValueError):
                    pass
            raise E2EProcessError(
                f"Process exited before {url} became healthy "
                f"(code={process.returncode}): {stderr}"
            )
        try:
            with urllib.request.urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError) as exc:
            last_error = exc
            time.sleep(0.05)
    raise E2EProcessError(f"Service health timeout for {url}: {last_error}")


def http_json(
    method: str,
    url: str,
    *,
    body: dict[str, Any] | None = None,
    bearer_token: str | None = None,
    timeout: float = 10.0,
) -> tuple[int, dict[str, Any]]:
    headers = {"Accept": "application/json"}
    payload = None
    if body is not None:
        payload = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if bearer_token is not None:
        headers["Authorization"] = f"Bearer {bearer_token}"
    request = urllib.request.Request(url, data=payload, headers=headers, method=method)
    try:
        response_context = urllib.request.urlopen(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        response_context = exc
    with response_context as response:
        raw = response.read()
        try:
            value = json.loads(raw.decode("utf-8")) if raw else {}
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise E2EProcessError(f"{method} {url} returned invalid JSON") from exc
        if not isinstance(value, dict):
            raise E2EProcessError(f"{method} {url} returned a non-object JSON response")
        return int(response.status), value


class ThreeProcessHarness:
    """Start/stop SCC, CAYU HTTP and native worker as separate OS processes."""

    def __init__(self, *, environment: dict[str, str], python: str | None = None) -> None:
        self.environment = dict(environment)
        self.python = python or sys.executable
        self.processes: list[subprocess.Popen[Any]] = []
        self.ports = {
            "scc": reserve_local_port(),
            "cayu": reserve_local_port(),
        }

    def _start(self, role: str, *, port: int | None = None) -> subprocess.Popen[Any]:
        command = [self.python, "-m", "e2e_support.process", role]
        if port is not None:
            command.extend(["--host", "127.0.0.1", "--port", str(port)])
        process = subprocess.Popen(
            command,
            env=self.environment,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.processes.append(process)
        return process

    def start_scc(self) -> str:
        process = self._start("scc-http", port=self.ports["scc"])
        url = f"http://127.0.0.1:{self.ports['scc']}"
        wait_for_http(url + "/healthz", process)
        return url

    def start_cayu(self) -> str:
        process = self._start("cayu-http", port=self.ports["cayu"])
        url = f"http://127.0.0.1:{self.ports['cayu']}"
        # CAYU's app router has no liveness endpoint contract of its own.
        # Probe the machine route with an intentionally invalid bearer; 401
        # proves the real router is mounted and fail-closed.
        deadline = time.monotonic() + 20.0
        last_status = None
        while time.monotonic() < deadline:
            if process.poll() is not None:
                wait_for_http(url + "/healthz", process, timeout=0.1)
            try:
                status, _ = http_json(
                    "GET", url + "/app/internal/scc/opportunity-evaluations/e2e-probe",
                    bearer_token="invalid-e2e-probe-token", timeout=0.5,
                )
                last_status = status
                if status == 401:
                    return url
            except (OSError, urllib.error.URLError):
                time.sleep(0.05)
                continue
            if last_status is not None:
                time.sleep(0.05)
        raise E2EProcessError(f"CAYU machine router did not become ready; last status={last_status}")

    def start_worker(self) -> subprocess.Popen[Any]:
        return self._start("cayu-worker")

    def close(self) -> None:
        for process in reversed(self.processes):
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
        self.processes.clear()

    def __enter__(self) -> "ThreeProcessHarness":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
