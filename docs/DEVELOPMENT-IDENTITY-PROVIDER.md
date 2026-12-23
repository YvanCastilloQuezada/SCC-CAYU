# SCC Development Identity Provider

Status: temporary development adapter. It is not approved for production.

## Scope

The provider lives inside `scc_core` and implements the existing `AuthenticatedPrincipal` / `principal_resolver` boundary. It does not create a second identity contract, database, permission engine or audit store.

- Local username/password authentication.
- Short-lived HMAC-SHA256 signed bearer tokens (default 15 minutes).
- Fixed issuer and audience checks.
- Server-side permission mapping. Token claims cannot grant permissions.
- Explicit development-environment and enable flags.
- No network login endpoint is exposed by this module. The host development harness calls `authenticate()` and sends the returned token as a bearer credential.

## Development configuration

Set these variables only in a local, untracked `.env` file:

```dotenv
SCC_ENVIRONMENT=development
SCC_DEV_IDP_ENABLED=true
SCC_DEV_IDP_SECRET=REPLACE_WITH_AT_LEAST_32_RANDOM_BYTES
SCC_DEV_IDP_ISSUER=scc-development
SCC_DEV_IDP_AUDIENCE=scc-local
SCC_DEV_IDP_TOKEN_TTL_SECONDS=900
SCC_DEV_IDP_USERS_JSON={"developer":{"password":"REPLACE_WITH_A_LONG_LOCAL_PASSWORD","principal_id":"dev:developer","permissions":["copilot:use","lifecycle:prepare"]}}
```

The password must contain at least 12 characters. The signing secret must contain at least 32 bytes. Do not commit real credentials or secrets. Keep the default development user limited to the permissions it needs; approval permissions are not granted by default.

## Composition

```python
from scc_core.dev_identity import build_development_principal_resolver_from_env
from scc_core.copilot_http import create_copilot_http_app

resolver = build_development_principal_resolver_from_env()
app = create_copilot_http_app(
    service,
    service_bearer_token,
    model=model,
    principal_resolver=resolver,
)
```

A local test harness can obtain a token with:

```python
from scc_core.dev_identity import DevelopmentIdentityProvider

provider = DevelopmentIdentityProvider.from_env()
access_token = provider.authenticate("developer", "local-development-password")
# SCC API headers:\n# Authorization: Bearer <SCC service token>\n# X-SCC-User-Authorization: Bearer <access_token>
```

The SCC service bearer token remains a separate service-to-service credential. The WSGI API reserves Authorization for that service token. Send the development user's token in X-SCC-User-Authorization; the resolver reads only that dedicated header. Do not use the service token as a human identity.

## Production replacement gate

This provider must not be enabled in production. The production deployment must replace it with a maintained identity provider / trusted verifier and explicit issuer, audience, signature/key-rotation, expiry, subject, permission-mapping, human-vs-service and project/resource-scope controls. Production composition must inject that provider's trusted resolver; it must not silently fall back to this development adapter.

The adapter does not itself provide a browser login flow, password reset, MFA, federation, user lifecycle, key rotation or a production-grade credential store.


## Interactive local token issuance

No HTTP login route is exposed. With the development variables loaded into the local process environment, issue a token interactively:

```bash
PYTHONPATH=packages/scc_governance/src python -m scc_core.dev_identity
```

The command prompts for the username and reads the password without echoing it. It prints only the short-lived user token to standard output; the header guidance is written to standard error. Send that token in `X-SCC-User-Authorization: Bearer <token>` and keep the SCC service credential in `Authorization: Bearer <service-token>`. Do not paste tokens into shell history, logs, tickets or committed files. This CLI is a local development convenience, not a production login mechanism.
