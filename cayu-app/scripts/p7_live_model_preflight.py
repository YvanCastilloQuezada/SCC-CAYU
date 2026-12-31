"""Non-destructive live-model preflight for the P7 specialist pipeline.

This checks the explicitly selected OpenAI-compatible endpoint and model. It
does not create CAYU tasks, publish SCC artifacts, approve a design, create a
Snapshot, or authorize execution.
"""
from __future__ import annotations

import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"required environment variable is missing: {name}")
    return value


def run_preflight(*, opener=urlopen) -> dict[str, str]:
    provider = _required_env("CAYU_PROVIDER")
    if provider not in {"ik-llama", "openai-chat", "openai", "openrouter"}:
        raise RuntimeError(
            "P7 live preflight supports only OpenAI-compatible providers "
            "(ik-llama, openai-chat, openai, openrouter)"
        )
    model = _required_env("CAYU_MODEL")
    if provider == "ik-llama":
        base_url = _required_env("IK_LLAMA_BASE_URL").rstrip("/")
        api_key = os.environ.get("IK_LLAMA_API_KEY", "").strip()
    elif provider == "openrouter":
        base_url = "https://openrouter.ai/api/v1"
        api_key = _required_env("OPENROUTER_API_KEY")
    else:
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        api_key = _required_env("OPENAI_API_KEY")

    headers = {"Authorization": f"Bearer {api_key or 'local-no-auth'}"}
    models_request = Request(f"{base_url}/models", headers=headers, method="GET")
    try:
        with opener(models_request, timeout=15) as response:
            models_payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"model endpoint preflight failed: {type(exc).__name__}") from exc

    model_rows = models_payload.get("data") if isinstance(models_payload, dict) else None
    if not isinstance(model_rows, list):
        raise RuntimeError("model endpoint returned an invalid /models response")
    available = {
        item.get("id") for item in model_rows
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    if model not in available:
        raise RuntimeError("CAYU_MODEL is not exposed by the selected provider /models endpoint")

    payload = json.dumps({
        "model": model,
        "messages": [{
            "role": "user",
            "content": "Reply with exactly: P7_LIVE_MODEL_PREFLIGHT_OK",
        }],
        "temperature": 0,
        "max_tokens": 32,
    }).encode("utf-8")
    request = Request(
        f"{base_url}/chat/completions",
        data=payload,
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with opener(request, timeout=60) as response:
            completion = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"live model inference failed: {type(exc).__name__}") from exc

    try:
        answer = completion["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, AttributeError) as exc:
        raise RuntimeError("provider returned an invalid chat-completion response") from exc
    if answer != "P7_LIVE_MODEL_PREFLIGHT_OK":
        raise RuntimeError("live model did not return the exact preflight sentinel")
    return {"provider": provider, "model": model, "inference": "PASS"}


if __name__ == "__main__":
    try:
        result = run_preflight()
    except RuntimeError as error:
        print(f"P7_LIVE_MODEL_PREFLIGHT=BLOCKED reason={error}", file=sys.stderr)
        raise RuntimeError("P7 live model preflight is blocked") from error
    print("P7_LIVE_MODEL_PREFLIGHT=PASS " + json.dumps(result, sort_keys=True))
