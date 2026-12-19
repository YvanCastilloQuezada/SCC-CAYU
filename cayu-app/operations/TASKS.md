# tasks capability

1. **Behavior:** Durable tasks and application-owned operation lifecycle wiring.
2. **Use it when:** the application needs durable tasks and application-owned operation lifecycle wiring.
3. **Project state:** configured by `[tool.cayu.scaffold]`.
4. **Restricted/unavailable:** selection grants no implicit model exposure, effect authority, credentials, network, runner, or lifecycle startup.
5. **Explicit seam:** `operations/tasks.py`, `operations/completion.py`.
6. **Verify:**
   - `uv run --no-sync cayu inspect --json`


## SCC-governed opportunity evaluation

The native task type `scc.opportunity.evaluate` is declared at app startup.
The trusted machine route `POST /app/internal/scc/opportunity-evaluations`
accepts only SCC dispatch payloads and requires
`Authorization: Bearer $CAYU_SCC_DISPATCH_TOKEN`. It is not an operator UI
route and does not accept browser identity as dispatch authority.

The submission function claims the SCC dispatch intent, uses SCC's fencing
token, marks submission started, and records the deterministic CAYU task ID
with the same worker identity and fencing token. SCC rejects a stale worker
attempting to record a runtime identity. Only then does the bridge create the
native CAYU task. The task ID is
`scc-opportunity-{intent_id}`; recovery verifies the exact task type and input
and never creates a replacement ID. The worker independently verifies the
canonical SCC authorization, request digest, submitted intent, and runtime
identity before model execution.

Required CAYU process configuration:

- `CAYU_SCC_DISPATCH_TOKEN`: shared machine-to-machine bearer secret.
- `SCC_API_BASE_URL`: SCC API base URL.
- `SCC_API_BEARER_TOKEN`: internal SCC service bearer token.
- `SCC_API_TIMEOUT_SECONDS`: optional positive request timeout.
- `SCC_API_ALLOW_INTERNAL_HTTP=true`: explicit opt-in for remote internal HTTP.

The SCC API process must configure `CAYU_SCC_DISPATCH_URL` to the complete
machine route and the same `CAYU_SCC_DISPATCH_TOKEN`.


Start the opportunity worker as a separately supervised process from
`cayu-app` after configuring the SCC API credentials:

```bash
uv run --no-sync python -m operations.opportunity_worker
```

The worker listens only for `scc.opportunity.evaluate` using CAYU's native
`run_task_worker()`. It is not started implicitly by `build_app()` or by the
HTTP server. Run it under the deployment's process supervisor and monitor its
exit status and logs.
