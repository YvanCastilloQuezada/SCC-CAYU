# Container deployment

## Service boundaries

Compose runs two independent application processes and two independent persistent volumes:

- **CAYU 0.28.0**: operational engine, published on host loopback port 8000.
- **SCC Governance API**: governance/identity service, published on host loopback port 8001 and reachable by CAYU over the private Compose network at `http://scc:8001`.

The SCC container is built from `Dockerfile.scc`; it does not import CAYU modules or mount the CAYU database. SCC state is persisted in `scc_data`; CAYU state remains in `cayu_data`.

## Required configuration

Copy `.env.example` to `.env` and replace every placeholder with independently generated random secrets:

- `SCC_API_BEARER_TOKEN`: outer API authentication shared with the CAYU SCC client.
- `SCC_WORKLOAD_TOKEN_KEYS`: SCC-side JSON key registry. Each key must have a unique key id, issuer, principal, motor, explicit permissions and a secret of at least 32 bytes.
- `SCC_WORKLOAD_HMAC_SECRET`: matching HMAC secret configured in the CAYU worker client.
- Workload issuer, principal, motor and audience values must match on both sides.

Never commit `.env`. The example values are placeholders, not usable credentials. Do not register or bind a production motor by direct SQL.\n\n### One-time initial motor bootstrap\n\n1. Generate a high-entropy token locally and calculate its SHA-256 digest. Put only the 64-character digest in `SCC_ADMIN_BOOTSTRAP_TOKEN_SHA256`; do not store the raw token in `.env`.\n2. Start the SCC service, then run the CLI interactively so the raw token is entered through a hidden prompt:\n\n   ```sh\n   docker compose exec scc scc-admin bootstrap-motor \\\n     --motor-id cayu-028 \\\n     --motor-type cayu-0.28.0 \\\n     --issuer scc-workloads \\\n     --principal-id cayu-worker \\\n     --operator-id operator:initial-bootstrap\n   ```\n\n3. Remove `SCC_ADMIN_BOOTSTRAP_TOKEN_SHA256` from `.env` and recreate the SCC container. The database retains an immutable one-time bootstrap guard, so the bootstrap cannot be repeated.\n\nThe CLI atomically registers the motor and binds its workload principal, recording append-only audit events. The bootstrap token authenticates possession of the one-time bootstrap capability; `--operator-id` is an asserted audit label, not an independently verified human identity. This command is not a substitute for a future human identity provider or ongoing admin API.

## Current security scope and limitations

- The SCC process refuses to start without a persistent absolute database path, a 32-byte API bearer secret and a non-empty workload key configuration.
- The four worker lifecycle routes additionally require a fresh, short-lived HMAC token and an active SCC motor/principal binding.
- The deployment currently has no human/service identity provider configured. Non-worker authenticated routes therefore remain fail-closed.
- The runtime adapter is deliberately unavailable in this service entry point. Starting SCC does not dispatch work to CAYU.
- `/healthz` is a minimal liveness endpoint; it does not claim database, CAYU, worker or governance readiness.
- Both services bind to loopback on the host. Do not expose them publicly until TLS, ingress authentication, network policy, secret rotation and operational monitoring are configured.

## Start and inspect

```sh
cp .env.example .env
# Edit .env and replace every secret placeholder.
docker compose config
docker compose build scc
docker compose up -d scc
docker compose ps
curl --fail http://127.0.0.1:8001/healthz
```

Do not start productive CAYU dispatch merely because the SCC container is healthy. The administrative motor registration/binding flow and cross-process lifecycle E2E must pass first.
