#!/usr/bin/env bash
# Read or switch a namespace's RBAC enforcement mode through its graph-manager pod.
#
#   flip.sh status [ns]   print the current mode
#   flip.sh on     [ns]   switch to enforce
#   flip.sh off    [ns]   switch to shadow
#   flip.sh ceilings [ns] list active orgs missing a Desktop or App Store ceiling
#   flip.sh refusals [ns] <since>  RBAC refusals since a UTC ISO time, grouped (read only)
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

if [ "$cmd" = "ceilings" ]; then
  # Read only. Under enforce an org with no ceiling is refused the app, so an org
  # listed here loses its Desktop or App Store the moment the namespace is locked.
  kubectl --context "$CONTEXT" -n "$ns" exec deploy/graph-manager -- \
    env FLIP_NS="$ns" python -c '
import asyncio, os, logging
logging.disable(logging.CRITICAL)
from graph_manager_service.core.config import settings as s
from graph_manager_service.repositories.factory import create_repository

Q = """
FOR d IN domains FILTER d.status == "active" AND d.metadata.fixture != true
  FOR alias IN ["desktop", "app-store"]
    LET u = FIRST(FOR u IN interactive_urls
      FILTER u.status == "active" AND u.name == CONCAT(d._key, ":", alias) RETURN u)
    // The backfill targets the app the route names, else the live app with that alias.
    LET target = u != null ? u.input.target_id : FIRST(FOR a IN interactive_applications
      FILTER a.alias == alias AND a.status == "active" SORT a._key RETURN a._key)
    LET has = target != null AND LENGTH(FOR e IN edges
      FILTER e._from == d._id AND e.type == "entitlement" AND e.status == "active"
        AND PARSE_IDENTIFIER(e._to).key == target LIMIT 1 RETURN 1) > 0
    FILTER NOT has
    RETURN [d.name, alias]
"""

async def main():
    repo = create_repository(backend=s.graph_backend, config=s.graph_backend_config)
    await repo.connect()
    try:
        ns = os.environ["FLIP_NS"]
        total = list(repo.db.aql.execute("FOR d IN domains FILTER d.status == \"active\" AND d.metadata.fixture != true COLLECT WITH COUNT INTO n RETURN n"))[0]
        missing = list(repo.db.aql.execute(Q))
        orgs = sorted({m[0] for m in missing})
        print(f"{ns}: {len(orgs)} of {total} active orgs (test fixtures left out) missing a baseline ceiling")
        for name, alias in missing:
            print(f"{ns}:   {name}: no {alias} ceiling")
    finally:
        await repo.disconnect()

asyncio.run(main())
' 2>&1 | grep -E "^(dev|qa):|Error|Traceback" || { echo "no result: check gcloud auth (run: gcloud auth login)" >&2; exit 1; }
  exit 0
fi

if [ "$cmd" = "refusals" ]; then
  # Read only. RBAC refusal rows in the audit collection since a UTC ISO time, grouped on
  # the server: reading the whole collection into the pod ran it out of memory on 7 Dec.
  since="${3:?usage: flip.sh refusals [dev|qa] <since, UTC ISO 8601>}"
  kubectl --context "$CONTEXT" -n "$ns" exec deploy/graph-manager -- \
    env FLIP_NS="$ns" FLIP_SINCE="$since" python -c '
import asyncio, json, os, logging
logging.disable(logging.CRITICAL)
from graph_manager_service.core.config import settings as s
from graph_manager_service.repositories.factory import create_repository

Q = """
FOR a IN audit
  FILTER a.input.action IN ["rbac_denied", "rbac_would_deny"] AND a.input.timestamp >= @since
  COLLECT action = a.input.action, operation = a.input.operation, resource = a.input.resource,
          required = a.input.required, tool = a.input.tool,
          who = a.input.caller_user_id || a.user_id
  AGGREGATE n = COUNT(1), first = MIN(a.input.timestamp), last = MAX(a.input.timestamp),
            reason = FIRST(a.input.reason)
  SORT n DESC
  LET u = who ? DOCUMENT("users", who) : null
  RETURN {n, action, operation, resource, required, tool, who, name: u.name,
          first, last, reason: SUBSTRING(reason, 0, 200)}
"""

async def main():
    repo = create_repository(backend=s.graph_backend, config=s.graph_backend_config)
    await repo.connect()
    try:
        ns, since = os.environ["FLIP_NS"], os.environ["FLIP_SINCE"]
        groups = list(repo.db.aql.execute(Q, bind_vars={"since": since}, stream=True))
        total = sum(g["n"] for g in groups)
        enforced = sum(g["n"] for g in groups if g["action"] == "rbac_denied")
        print(f"{ns}: {total} refusals since {since} ({enforced} enforced) in {len(groups)} groups")
        for g in groups:
            print(f"{ns}: " + json.dumps(g))
    finally:
        await repo.disconnect()

asyncio.run(main())
' 2>&1 | grep -E "^(dev|qa):|Error|Traceback" || { echo "no result: check gcloud auth (run: gcloud auth login)" >&2; exit 1; }
  exit 0
fi

case "$cmd" in
  status) mode="" ;;
  on|enforce) mode="enforce" ;;
  off|shadow) mode="shadow" ;;
  *) echo "usage: flip.sh status|on|off|ceilings|refusals [dev|qa]" >&2; exit 2 ;;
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
