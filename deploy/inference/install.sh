#!/usr/bin/env bash

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ENV_SOURCE="${SCRIPT_DIR}/scc-llama.env.example"
ENV_TARGET="/etc/default/scc-llama"
UNIT_DIR="/etc/systemd/system"
UNITS=("scc-llama-3060.service" "scc-llama-a400.service")

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  return 1
}

main() {
  if [[ "${EUID}" -ne 0 ]]; then
    fail "Run with sudo: sudo bash deploy/inference/install.sh" || return 1
  fi
  if ! command -v systemctl >/dev/null 2>&1; then
    fail "systemctl is required." || return 1
  fi
  if ! command -v nvidia-smi >/dev/null 2>&1; then
    fail "nvidia-smi is required." || return 1
  fi
  if [[ ! -r "${ENV_SOURCE}" ]]; then
    fail "Missing ${ENV_SOURCE}" || return 1
  fi

  if [[ -e "${ENV_TARGET}" && "${SCC_INFERENCE_OVERWRITE_ENV:-0}" != "1" ]]; then
    fail "${ENV_TARGET} already exists. Review it; to replace explicitly, rerun with SCC_INFERENCE_OVERWRITE_ENV=1." || return 1
  fi

  # shellcheck disable=SC1090
  source "${ENV_SOURCE}"

  if [[ ! -x "${SCC_LLAMA_BIN}" ]]; then
    fail "ik_llama.cpp binary not executable: ${SCC_LLAMA_BIN}" || return 1
  fi
  if [[ ! -r "${SCC_LLAMA_3060_MODEL}" ]]; then
    fail "12B model not readable: ${SCC_LLAMA_3060_MODEL}" || return 1
  fi
  if [[ ! -r "${SCC_LLAMA_A400_MODEL}" ]]; then
    fail "E2B model not readable: ${SCC_LLAMA_A400_MODEL}" || return 1
  fi

  for unit in "${UNITS[@]}"; do
    if [[ ! -r "${SCRIPT_DIR}/${unit}" ]]; then
      fail "Missing unit file: ${unit}" || return 1
    fi
  done

  install -d -m 0755 /etc/default || return 1
  if [[ ! -e "${ENV_TARGET}" || "${SCC_INFERENCE_OVERWRITE_ENV:-0}" == "1" ]]; then
    install -m 0644 "${ENV_SOURCE}" "${ENV_TARGET}" || return 1
  fi

  for unit in "${UNITS[@]}"; do
    install -m 0644 "${SCRIPT_DIR}/${unit}" "${UNIT_DIR}/${unit}" || return 1
  done

  systemctl daemon-reload || return 1
  systemctl enable "${UNITS[@]}" || return 1

  printf '\nInstalled and enabled units:\n'
  systemctl is-enabled scc-llama-3060.service scc-llama-a400.service || true

  # Never kill or take over manually launched processes.
  local ports_in_use=0
  local port
  for port in 11810 11811; do
    if ss -lntH "sport = :${port}" 2>/dev/null | grep -q .; then
      printf 'Port %s is already occupied; leaving its process untouched.\n' "${port}"
      ports_in_use=1
    fi
  done

  if [[ "${ports_in_use}" -ne 0 ]]; then
    cat <<'EOF'

Units are installed and enabled, but were NOT started because one or more
ports are already occupied. Stop existing servers gracefully only after
reviewing their PIDs, then run:

  sudo systemctl start scc-llama-3060.service
  sudo systemctl start scc-llama-a400.service
  bash deploy/inference/verify.sh

No existing inference process was killed or replaced.
EOF
    return 0
  fi

  systemctl start scc-llama-3060.service || return 1
  systemctl start scc-llama-a400.service || return 1

  printf '\nServices started. Run deploy/inference/verify.sh as the arki user.\n'
  return 0
}

main "$@"
