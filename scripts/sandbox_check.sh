#!/bin/sh
# Run TodoCorp's checks on one workspace inside the Docker sandbox. Usage: sandbox_check.sh <workspace>
# The workspace must be under .agent-workspaces/. No network, read-only mount, limited resources.
set -eu
ws=$(cd "$1" && pwd -P)
root=$(cd "$(dirname "$0")/.." && pwd -P)
case "$ws" in
  "$root/.agent-workspaces/"*) ;;
  *) echo "workspace must be inside $root/.agent-workspaces" >&2; exit 2 ;;
esac
exec docker run --rm \
  --network none \
  --read-only --tmpfs /tmp:rw,size=256m \
  --memory 1g --cpus 1 --pids-limit 256 \
  --cap-drop ALL --security-opt no-new-privileges \
  -v "$ws:/work:ro" \
  todocorp-sandbox:dev
