#!/usr/bin/env python3
"""Check each of Stephen's open tickets against the MRs that carry its key.

Usage: tickets.py <status-json>

<status-json> is a file holding {"KEY": "Status", ...} for his Peer Review and In Progress
tickets (the skill writes it from one JQL). Prints JSON, one row per ticket:

  {"key", "status", "mrs": [{ref, url, state, author, merged_at, closed_at, on_merge,
   superseded_by}], "verdict", "move_to", "why"}

verdicts:
  move        the MRs say where the ticket belongs and it isn't there; `move_to` says where
  flag        something is off but the MRs don't say what to do; `why` says what
  ok          the ticket is where its MRs say it should be
`on_merge` is "QA", "Done" or "In Progress" from an MR description's "On merge" line, or null.
`superseded_by` is the MR a closed MR's last note says replaced it, if that note names one.
"""
import json, re, subprocess, sys
from urllib.parse import quote

ME = "swmcc_whitespace"
ON_MERGE = re.compile(r"On merge:\**\s*(?:move|keep|leave)\b[^\n]*?\b(QA|Done|In Progress)\b", re.I)
MR_REF = re.compile(r"(?:[\w.-]+)?!(\d+)")


def api(path):
    out = subprocess.run(["glab", "api", path], capture_output=True, text=True)
    if out.returncode:
        return None
    try:
        return json.loads(out.stdout)
    except json.JSONDecodeError:
        return None


def on_merge(description):
    m = ON_MERGE.search((description or "")[:1200])
    if not m:
        return None
    word = m.group(1).lower()
    return {"qa": "QA", "done": "Done", "in progress": "In Progress"}[word]


def superseded_by(mr):
    notes = api(f"projects/{mr['project_id']}/merge_requests/{mr['iid']}/notes?sort=desc&per_page=20") or []
    for n in notes:
        if n.get("system"):
            continue
        body = n.get("body") or ""
        if re.search(r"in favour of|superseded|replaced by|duplicate of", body, re.I):
            m = MR_REF.search(body)
            return f"!{m.group(1)}" if m else "named in its closing note"
    return None


def mrs_for(key):
    rows = api(f"groups/whitedotspace/merge_requests?search={quote(key)}&in=title,source_branch&per_page=30") or []
    out = []
    for mr in rows:
        if key not in (mr.get("title") or "") + (mr.get("source_branch") or ""):
            continue
        row = {
            "ref": mr["references"]["full"].split("/")[-1],
            "url": mr["web_url"],
            "state": mr["state"],
            "draft": mr.get("draft", False),
            "author": mr["author"]["username"],
            "merged_at": (mr.get("merged_at") or "")[:16] or None,
            "closed_at": (mr.get("closed_at") or "")[:16] or None,
            "on_merge": on_merge(mr.get("description")),
            "superseded_by": None,
        }
        if mr["state"] == "closed":
            row["superseded_by"] = superseded_by(mr)
        out.append(row)
    return sorted(out, key=lambda r: r["merged_at"] or r["closed_at"] or "9999")


def judge(status, mrs):
    open_ = [m for m in mrs if m["state"] == "opened"]
    merged = [m for m in mrs if m["state"] == "merged"]
    closed = [m for m in mrs if m["state"] == "closed"]
    if not mrs:
        if status == "Peer Review":
            return "flag", None, "in Peer Review with no MR carrying its key"
        return "ok", None, "no MR yet"
    if open_:
        live = [m for m in open_ if not m["draft"]]
        if status == "In Progress" and live and all(m["on_merge"] != "In Progress" for m in live):
            return "flag", None, f"{live[0]['ref']} is open for review but the ticket is In Progress"
        return "ok", None, "an MR is still open"
    if merged:
        last = merged[-1]
        target = last["on_merge"]
        if target is None:
            return "flag", None, f"{last['ref']} merged {last['merged_at']} with no On merge line"
        if target != status:
            return "move", target, f"{last['ref']} merged {last['merged_at']}; its On merge line says {target}"
        return "ok", None, f"{last['ref']} merged and says {target}"
    last = closed[-1]
    by = last["superseded_by"]
    if by:
        return "flag", None, f"{last['ref']} was closed in favour of {by}; check that landed, then close the ticket"
    return "flag", None, f"{last['ref']} was closed unmerged and nothing replaced it"


def main():
    statuses = json.load(open(sys.argv[1]))
    rows = []
    for key, status in sorted(statuses.items(), key=lambda kv: int(kv[0].split("-")[1])):
        mrs = mrs_for(key)
        verdict, move_to, why = judge(status, mrs)
        rows.append({"key": key, "status": status, "mrs": mrs, "verdict": verdict, "move_to": move_to, "why": why})
    json.dump(rows, sys.stdout, indent=1)


if __name__ == "__main__":
    main()
