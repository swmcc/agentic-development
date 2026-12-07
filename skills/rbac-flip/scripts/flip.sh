#!/usr/bin/env bash
# Read or switch a namespace's RBAC enforcement mode through its graph-manager pod.
#
#   flip.sh status [ns]   print the current mode
#   flip.sh on     [ns]   switch to enforce
#   flip.sh off    [ns]   switch to shadow
#
# ns defaults to dev. Only dev and qa are allowed: anything else is refused.
# The write goes through graph-manager's SecurityService, so it is audited and
# bypasses the engine's gate (enforce can never lock you out of switching back).
set -euo pipefail

CONTEXT="gke_engineering-076541_europe-west2_engineering"
cmd="${1:-status}"
ns="${2:-dev}"

case "$ns" in
  dev|qa) ;;
  *) echo "refused: '$ns' is not dev or qa" >&2; exit 2 ;;
esac

case "$cmd" in
  status) mode="" ;;
  on|enforce) mode="enforce" ;;
  off|shadow) mode="shadow" ;;
  *) echo "usage: flip.sh status|on|off [dev|qa]" >&2; exit 2 ;;
esac

kubectl --context "$CONTEXT" -n "$ns" exec deploy/graph-manager -- \
  env FLIP_MODE="$mode" FLIP_NS="$ns" python -c '
import asyncio, os, logging
logging.disable(logging.CRITICAL)
from graph_manager_service.core.config import settings as s
from graph_manager_service.repositories.factory import create_repository
from graph_manager_service.services.security_service import SecurityService

async def main():
    repo = create_repository(backend=s.graph_backend, config=s.graph_backend_config)
    await repo.connect()
    try:
        svc = SecurityService(repo)
        before = (await svc.get_enforcement_mode()).mode
        want = os.environ["FLIP_MODE"]
        ns = os.environ["FLIP_NS"]
        if not want:
            print(f"{ns}: {before}")
        elif want == before:
            print(f"{ns}: already {before}, nothing changed")
        else:
            after = (await svc.set_enforcement_mode(want)).mode
            print(f"{ns}: {before} -> {after}")
    finally:
        await repo.disconnect()

asyncio.run(main())
' 2>&1 | grep -E "^(dev|qa):|Error|Traceback|refused" || { echo "no result: check gcloud auth (run: gcloud auth login)" >&2; exit 1; }
