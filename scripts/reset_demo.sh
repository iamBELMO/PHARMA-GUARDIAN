#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${1:-}" != "--confirm" ]]; then
  printf 'Stop the app first. This replaces synthetic data, missions and orders. Usage: ./scripts/reset_demo.sh --confirm [--as-of YYYY-MM-DD]\n'
  exit 1
fi
shift
.venv/bin/python -m guardian.launch --check-stopped
.venv/bin/python -m guardian.seed --reset "$@"
