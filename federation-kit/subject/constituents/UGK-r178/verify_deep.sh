#!/usr/bin/env bash
# POSIX convenience wrapper only. Authoritative orchestration lives in tools/verify_deep.py;
# authoritative aggregate semantics live in the pure tools/verify_deep_bundle.py / verify_bundle().
set -eu
REPO="$(cd "$(dirname "$0")" && pwd)"
exec "${PYTHON:-python3}" "$REPO/tools/verify_deep.py" "$@"
