# Security and deployment boundary

## Defaults

- The published compose configuration binds to `127.0.0.1`.
- No privileged containers.
- No host Docker socket mount.
- No host home-directory mount.
- Provider and operator secrets are injected through environment variables.
- `.env` is ignored by Git.
- Durable state resides in a dedicated named volume.
- No public ingress is enabled by default.

## Important limits

Docker containers share the host kernel. A Docker coding sandbox is not equivalent to a VM or a hostile-code isolation boundary. Use only trusted repositories and the exact execution design supported by Cayu 0.28.0. Never expose credentials to the coding sandbox.

## Production checklist

- [ ] Strong unique operator credentials.
- [ ] Reverse proxy with TLS and explicit authentication.
- [ ] Firewall allows only intended ingress.
- [ ] Secrets managed outside source control.
- [ ] Resource limits set from measured workloads.
- [ ] Backups encrypted and restore-tested.
- [ ] Project/resource authorization verified.
- [ ] Tool side effects require explicit approval.
- [ ] Logs and diagnostic bundles redacted and access-controlled.
- [ ] No unauthenticated `--dev` service reachable from the network.
