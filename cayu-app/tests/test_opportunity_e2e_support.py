from __future__ import annotations

from types import SimpleNamespace

from e2e_support.runtime import _CrossProcessScriptedProvider, _structured_result


def _request(text: str):
    return SimpleNamespace(
        messages=[
            SimpleNamespace(
                role=SimpleNamespace(value="user"),
                content=[SimpleNamespace(text=text)],
            )
        ]
    )


def test_deterministic_provider_returns_schema_shaped_opinion():
    result = _structured_result(_request("disciplina: estrategia, alineación y oportunidad"))
    assert result["position"] == "CONDITIONAL"
    assert result["evidence"][0]["source_ref"] == "e2e:request"


def test_deterministic_provider_selects_red_team_integrator_and_reviewer():
    red_team = _structured_result(_request("refuta independientemente los dictámenes"))
    integrator = _structured_result(_request("consolida sin alterar los dictámenes"))
    reviewer = _structured_result(_request(
        "Audita de forma independiente la coherencia del expediente, la "
        "trazabilidad de afirmaciones a evidencias, cobertura de requisitos "
        "y pruebas, riesgos y contradicciones. Devuelve approved=false "
        "si existe cualquier issue critical o important."
    ))

    assert set(red_team) == {
        "summary", "objections", "unresolved_questions", "risks", "affected_opinions"
    }
    assert integrator["recommendation"] == "PIVOT"
    assert reviewer == {"approved": True, "issues": [], "suggestions": []}


def test_provider_emits_structured_output_and_measured_usage():
    events = tuple(_CrossProcessScriptedProvider._respond(_request("independent quality review")))

    assert len(events) == 2
    assert events[0].type.value == "tool_call"
    assert events[0].payload["arguments"]["output"] == {
        "approved": True, "issues": [], "suggestions": []
    }
    usage = events[1].payload["usage"]
    assert usage == {"input_tokens": 32, "output_tokens": 16, "total_tokens": 48}


def test_provider_execution_identity_is_stable_across_instances():
    first = _CrossProcessScriptedProvider().execution_profile_identity
    second = _CrossProcessScriptedProvider().execution_profile_identity

    assert first == second
    assert first.name == "scc_cayu.e2e.scripted_provider"


def test_provider_recognizes_actual_reviewer_prompt_without_role_label():
    prompt = (
        "Audita de forma independiente la coherencia del expediente, la "
        "trazabilidad de afirmaciones a evidencias, cobertura de requisitos "
        "y pruebas, riesgos y contradicciones. Devuelve approved=false "
        "si existe cualquier issue critical o important."
    )
    result = _structured_result(_request(prompt))
    assert result == {"approved": True, "issues": [], "suggestions": []}


def test_independent_http_process_mounts_machine_router_on_real_cayu_server(monkeypatch):
    import sys
    from types import SimpleNamespace
    import e2e_support.process as process

    app = object()
    calls = {}
    server = SimpleNamespace(
        include_router=lambda router: calls.setdefault("router", router)
    )
    config = object()
    router = object()

    monkeypatch.setattr(process, "_build_app", lambda: app)
    monkeypatch.setitem(sys.modules, "uvicorn", SimpleNamespace(
        run=lambda target, **kwargs: calls.update(uvicorn=(target, kwargs))
    ))
    import cayu.server as cayu_server
    import integrations.http as http_integration
    monkeypatch.setattr(cayu_server, "ServerConfig", SimpleNamespace(
        local_development=lambda: config
    ))
    monkeypatch.setattr(cayu_server, "create_server", lambda actual, *, config: (
        calls.update(create_server=(actual, config)) or server
    ))
    monkeypatch.setattr(http_integration, "build_router", lambda actual, **kwargs: (
        calls.update(build_router=(actual, kwargs)) or router
    ))

    process.serve_cayu(host="127.0.0.1", port=8765)

    assert calls["create_server"] == (app, config)
    assert calls["build_router"] == (
        app, {"development": True, "auth": None}
    )
    assert calls["router"] is router
    assert calls["uvicorn"] == (
        server,
        {"host": "127.0.0.1", "port": 8765, "lifespan": "on", "log_level": "warning"},
    )


def test_independent_worker_process_runs_native_worker_and_closes_app(monkeypatch):
    import asyncio
    import e2e_support.process as process
    import e2e_support.runtime as runtime

    calls = []
    class App:
        def close(self):
            calls.append("closed")

    app = App()
    async def worker(actual, stop):
        calls.append(("worker", actual, stop.is_set()))
        stop.set()

    monkeypatch.setattr(process, "_build_app", lambda: app)
    monkeypatch.setattr(runtime, "run_worker", worker)
    asyncio.run(process.run_native_worker())

    assert calls[0][0] == "worker"
    assert calls[0][1] is app
    assert calls[-1] == "closed"


def test_independent_scc_process_uses_deployment_factory(monkeypatch):
    import sys
    from types import SimpleNamespace
    import e2e_support.process as process

    application = object()
    calls = {}
    class Server:
        def __enter__(self):
            calls["entered"] = True
            return self
        def __exit__(self, *args):
            calls["closed"] = True
        def serve_forever(self):
            calls["served"] = True

    monkeypatch.setitem(sys.modules, "scc_core.server", SimpleNamespace(
        create_deployment_app=lambda: application
    ))
    monkeypatch.setitem(sys.modules, "wsgiref.simple_server", SimpleNamespace(
        make_server=lambda host, port, app: (
            calls.update(server=(host, port, app)) or Server()
        )
    ))

    process.serve_scc(host="127.0.0.1", port=8766)

    assert calls["server"] == ("127.0.0.1", 8766, application)
    assert calls["entered"] and calls["served"] and calls["closed"]


def test_three_process_harness_launches_distinct_roles_and_stops_processes(monkeypatch):
    from types import SimpleNamespace
    import e2e_support.orchestrator as orchestrator

    launched = []
    class FakeProcess:
        def __init__(self, command, **kwargs):
            self.command = command
            self.kwargs = kwargs
            self.returncode = None
            self.terminated = False
        def poll(self):
            return self.returncode
        def terminate(self):
            self.terminated = True
            self.returncode = 0
        def wait(self, timeout=None):
            return self.returncode
        def kill(self):
            self.returncode = -9

    monkeypatch.setattr(orchestrator.subprocess, "Popen", FakeProcess)
    harness = orchestrator.ThreeProcessHarness(environment={"E2E": "1"})
    scc = harness._start("scc-http", port=harness.ports["scc"])
    cayu = harness._start("cayu-http", port=harness.ports["cayu"])
    worker = harness.start_worker()

    assert [item.command[3] for item in harness.processes] == [
        "scc-http", "cayu-http", "cayu-worker"
    ]
    assert scc.command[-1] == str(harness.ports["scc"])
    assert cayu.command[-1] == str(harness.ports["cayu"])
    harness.close()
    assert all(item.terminated for item in (scc, cayu, worker))
    assert harness.processes == []
