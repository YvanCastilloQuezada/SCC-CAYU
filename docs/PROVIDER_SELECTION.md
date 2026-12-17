# Model provider selection

The initial scaffold uses the official neutral provider. It is not a functioning inference backend.

Before enabling live work:
1. Review the generated `cayu-app/configuration/settings.py` and `configuration/providers.py`.
2. Read the provider's package-shipped guide using `uv run cayu guide` and the generated README.
3. Choose the provider based on endpoint locality, model compatibility, structured output/tool-call support, latency, context capacity, and operating cost.
4. Configure only the variables that the generated 0.28.0 code actually reads.
5. Keep secrets in an ignored local `.env` or managed secret store.
6. Run provider diagnostics, then execute an actual model request.
7. Record exact model identifier, provider version/configuration, context limits, concurrency, and measured latency.

For a local runtime, verify endpoint reachability from inside the eventual container. A host address such as 127.0.0.1 from inside Docker refers to the container itself, not the host. Do not use host networking as a shortcut without an explicit security review.

No model or provider is hard-coded here because the correct selection depends on the model endpoint and available credentials on the deployment host.
