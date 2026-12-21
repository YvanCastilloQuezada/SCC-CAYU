# SCC dual-GPU inference preset — ik_llama.cpp

This preset defines two independent local inference services for the Arki-001 host.

| Service | Model | GPU selector | Port | Context | Generation limit |
|---|---|---:|---:|---:|
| `scc-llama-3060` | Gemma 4 12B Agentic Q6_K | `CUDA0` | 11810 | 98,304 | 2,048 tokens |
| `scc-llama-a400` | Gemma 4 E2B IT Q6_K | `CUDA1` | 11811 | 49,152 | 2,048 tokens |

The selectors preserve the mapping observed in the running host processes. Do not infer CUDA numbering from the `nvidia-smi` index. Confirm the mapping from the server startup logs and per-process GPU memory after any driver, runtime, or visibility change.

## Important evidence boundary

The host reported ik_llama.cpp server version `5413 (528fc2ab)`. The 12B and E2B processes were observed running on ports 11810 and 11811 respectively. The E2B GGUF path below is the path recorded in the repository benchmark evidence.

Both services use ik_llama.cpp `--predict 2048`, which sets the default maximum generation budget to 2,048 tokens per inference (subject to any per-request API override). This is a generation limit, not a change to the prompt context window.

The configured context and batch values are an operational preset, not a guarantee of sustained production capacity. In particular, the 12B target leaves little VRAM headroom on a 12 GiB card. The E2B 49,152 context preset is not equivalent to the separate documented 65,536 + MTP benchmark; this service does not enable MTP.

## Files

- `scc-llama-3060.service`: systemd unit for the 12B service.
- `scc-llama-a400.service`: systemd unit for the E2B service.
- `scc-llama.env.example`: host-specific paths and runtime settings.
- `install.sh`: installs units and environment, enables them, and starts them only when their ports are free.
- `verify.sh`: waits for both health endpoints and checks HTTP status.

## Install

From the repository root:

```bash
sudo bash deploy/inference/install.sh
```

The installer refuses to overwrite an existing `/etc/default/scc-llama` unless `SCC_INFERENCE_OVERWRITE_ENV=1` is explicitly supplied. Review the environment file before starting the services.

If ports 11810 or 11811 are already occupied by manually launched servers, installation will place and enable the units but will not kill or replace those processes. Migrate deliberately:

```bash
sudo systemctl start scc-llama-3060.service
sudo systemctl start scc-llama-a400.service
bash deploy/inference/verify.sh
```

Only run those start commands after the existing manually launched processes have been stopped gracefully.

## Operations

```bash
sudo systemctl status scc-llama-3060 scc-llama-a400
sudo journalctl -u scc-llama-3060 -f
sudo journalctl -u scc-llama-a400 -f
sudo systemctl restart scc-llama-3060
sudo systemctl restart scc-llama-a400
bash deploy/inference/verify.sh
nvidia-smi
```

Both endpoints bind to `127.0.0.1`; they are not exposed to the LAN. CAYU/SCC integrations should consume the OpenAI-compatible API endpoints:

- `http://127.0.0.1:11810/v1`
- `http://127.0.0.1:11811/v1`

Do not configure credentials or secrets in this preset. Do not add model binaries to Git.

## Acceptance boundary

A successful systemd start or `/health` response proves process availability only. Before declaring production acceptance, run actual inference on both endpoints simultaneously, a sustained-load test, long-context retrieval tests, restart-isolation tests, and VRAM monitoring. Record results separately in `docs/benchmarks/`.

SCC governs the approved model catalog and policy. These host-level systemd services own process lifecycle. CAYU consumes the endpoints through its configured provider; it must not manage host processes or duplicate the inference runtime.
