#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ENV_SOURCE="${SCRIPT_DIR}/scc-llama.env.example"
ENV_TARGET="/etc/default/scc-llama"
UNIT_DIR="/etc/systemd/system"
UNITS=("scc-llama-3060.service" "scc-llama-a400.service")

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

[[ "${EUID}" -eq 0 ]] || fail "Run with sudo: sudo bash deploy/inference/install.sh"
command -v systemctl >/dev/null 2>&1 || fail "systemctl is required."
command -v nvidia-smi >/dev/null 2>&1 || fail "nvidia-smi is required."
[[ -r "${ENV_SOURCE}" ]] || fail "Missing ${ENV_SOURCE}"

if [[ -e "${ENV_TARGET}" && "${SCC_INFERENCE_OVERWRITE_ENV:-0}" != "1" ]]; then
  fail "${ENV_TARGET} already exists. Review it; to replace explicitly, rerun with SCC_INFERENCE_OVERWRITE_ENV=1."
fi

# Validate the preset's model and binary paths before installing units.
# shellcheck disable=SC1090
source "${ENV_SOURCE}"
[[ -x "${SCC_LLAMA_BIN}" ]] || fail "ik_llama.cpp binary not executable: ${SCC_LLAMA_BIN}"
[[ -r "${SCC_LLAMA_3060_MODEL}" ]] || fail "12B model not readable: ${SCC_LLAMA_3060_MODEL}"
[[ -r "${SCC_LLAMA_A400_MODEL}" ]] || fail "E2B model not readable: ${SCC_LLAMA_A400_MODEL}"

install -d -m 0755 /etc/default
install -m 0644 "${ENV_SOURCE}" "${ENV_TARGET}"
for unit in "${UNITS[@]}"; do
  [[ -r "${SCRIPT_DIR}/${unit}" ]] || fail "Missing unit file: ${unit}"
  install -m 0644 "${SCRIPT_DIR}/${unit}" "${UNIT_DIR}/${unit}"
done

systemctl daemon-reload
systemctl enable "${UNITS[@]}"

printf '\nInstalled and enabled units:\n'
systemctl is-enabled scc-llama-3060.service scc-llama-a400.service || true

# Do not kill or take over manually launched processes.
PORTS_IN_USE=0
for port in 11810 11811; do
  if ss -lntH "sport = :${port}" 2>/dev/null | grep -q .; then
    printf 'Port %s is already occupied; leaving its process untouched.\n' "${port}"
    PORTS_IN_USE=1
  fi
done

if [[ "${PORTS_IN_USE}" -ne 0 ]]; then
  cat <<'EOF'

Units are installed and enabled, but were NOT started because one or more
ports are already occupied. Stop the existing manually launched servers
gracefully after reviewing their PIDs, then run:

  sudo systemctl start scc-llama-3060.service
  sudo systemctl start scc-llama-a400.service
  bash deploy/inference/verify.sh

No existing inference process was killed or replaced.
EOF
  exit 0
fi

systemctl start scc-llama-3060.service
systemctl start scc-llama-a400.service

printf '\nServices started. Run deploy/inference/verify.sh as the arki user.\n'
