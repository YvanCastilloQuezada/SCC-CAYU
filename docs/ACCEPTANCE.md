# Acceptance matrix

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
