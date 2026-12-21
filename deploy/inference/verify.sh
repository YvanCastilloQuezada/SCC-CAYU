#!/usr/bin/env bash

HOST="${SCC_LLAMA_HOST:-127.0.0.1}"
TIMEOUT_SECONDS="${SCC_LLAMA_HEALTH_TIMEOUT:-180}"

check_health() {
  local name="$1"
  local port="$2"
  local deadline=$((SECONDS + TIMEOUT_SECONDS))
  local body=""
  local code=""

  printf 'Waiting for %s on %s:%s' "$name" "$HOST" "$port"
  while (( SECONDS < deadline )); do
    code="$(curl -sS --connect-timeout 2 --max-time 5 -o "/tmp/scc-llama-health-${port}.json" -w '%{http_code}' "http://${HOST}:${port}/health" 2>/dev/null || true)"
    if [[ "${code}" == "200" ]]; then
      body="$(cat "/tmp/scc-llama-health-${port}.json")"
      if grep -q '"status"[[:space:]]*:[[:space:]]*"ok"' <<<"${body}"; then
        printf '\nPASS %s: HTTP 200 %s\n' "$name" "$body"
        return 0
      fi
    fi
    printf '.'
    sleep 2
  done

  printf '\nFAIL %s did not become healthy within %s seconds.\n' "$name" "$TIMEOUT_SECONDS" >&2
  return 1
}

main() {
  local failed=0
  check_health "Gemma 4 12B / RTX 3060" 11810 || failed=1
  check_health "Gemma 4 E2B / RTX A400" 11811 || failed=1

  printf '\n=== systemd ===\n'
  systemctl --no-pager --full status scc-llama-3060.service scc-llama-a400.service || failed=1

  printf '\n=== GPU memory ===\n'
  nvidia-smi --query-gpu=index,name,memory.used,memory.total --format=csv || failed=1

  if [[ "${failed}" -ne 0 ]]; then
    printf '\nInference acceptance: FAILED\n' >&2
    return 1
  fi

  printf '\nBoth inference health endpoints are responding. This is a health check, not full production acceptance.\n'
  return 0
}

main "$@"
