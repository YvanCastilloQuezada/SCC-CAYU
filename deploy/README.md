# Container deployment

Compose publishes only on loopback. The application bind address inside the container is 0.0.0.0 so the host port forward works; host ingress is still 127.0.0.1 only.

The healthcheck path must be confirmed against the generated 0.28.0 server contract before production deployment. If the generated server does not expose `/health`, replace the healthcheck with its documented endpoint. Do not infer health from an open TCP port.
