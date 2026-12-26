# Acceptance matrix

**Alcance:** esta matriz conserva los checks del scaffold CAYU 0.28.0. No es la matriz de aceptación integral de SCC–CAYU. La E2E gobernada entre procesos, worker nativo, recibo, readback y recuperación se rige por [00-RUTA-COMPLETA-E2E-SCC-CAYU.md](00-RUTA-COMPLETA-E2E-SCC-CAYU.md) y por el documento rector [00-SCC-CAYU-REFINAL.md](00-SCC-CAYU-REFINAL.md).

| Gate | Test | Evidence required | State |
|---|---|---|---|
| Version | `uv run cayu version` | exact 0.28.0 | Not run |
| Scaffold integrity | `cayu inspect --json` | valid generated manifest | Not run |
| Static app check | `cayu check --fail-on warning --json` | zero warnings/errors | Not run |
| Unit tests | `uv run pytest -q` | full passing output | Not run |
| Behavioral eval | `uv run cayu eval run` | report with pass/fail details | Not run |
| Live provider | provider smoke script | actual completed inference | Blocked: provider not selected |
| Persistence | restart test | same task/session state after restart | Not run |
| Approval | gated side-effect test | effect not run before approval | Not run |
| Docker | Compose build and health | container health and logs | Not run |
| Security | auth/loopback/network tests | observed settings and denied unauthorized requests | Not run |

No item may be marked PASS based on successful file creation alone.


## Acceptance gate — native CAYU task creation receipt

A governed E2E is not accepted as replay-safe until the SCC operation identity and request digest are passed through a supported public CAYU boundary that invokes native `TaskCreationOperation` and returns its durable receipt. The current public scoped `POST /tasks` route invokes `TaskStore.create_task`; deterministic task IDs and existing-task lookup do not prove atomic create/replay after an ambiguous timeout. Required tests: exact replay, conflicting content under the same operation ID, restart recovery, cancellation after commit and receipt-write rollback.
