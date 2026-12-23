#!/bin/sh
# Runs inside the sandbox container. /work is the workspace, mounted read-only.
# Copies it to a writable temp dir (no caches leak back), then runs every check.
set -u
cp -r /work /tmp/ws && cd /tmp/ws || { echo "SANDBOX CHECK: FAIL (could not copy workspace)"; exit 1; }
export PYTHONDONTWRITEBYTECODE=1
status=0
echo "== ruff check";  python -m ruff check . || status=1
echo "== ruff format"; python -m ruff format --check . || status=1
echo "== mypy";        python -m mypy || status=1
echo "== pytest";      timeout 180 python -m pytest -q -p no:cacheprovider || status=1
if [ "$status" -eq 0 ]; then echo "SANDBOX CHECK: PASS"; else echo "SANDBOX CHECK: FAIL"; fi
exit "$status"
