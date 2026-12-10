#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m playwright install chromium
exec .venv/bin/python -m pytest -q tests "$@"
