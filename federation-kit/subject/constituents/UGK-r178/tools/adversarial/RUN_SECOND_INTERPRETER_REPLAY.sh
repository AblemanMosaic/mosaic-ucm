#!/usr/bin/env bash
set -euo pipefail
PYTHON="${PYTHON:-python3.12}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
exec "$PYTHON" "$SCRIPT_DIR/RUN_SECOND_INTERPRETER_REPLAY.py" "$@"
