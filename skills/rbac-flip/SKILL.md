---
name: rbac-flip
description: Turn RBAC enforcement on or off (enforce / shadow) on dev or qa, or check which mode a namespace is in. Use when the user types /rbac-flip, or says "flip dev", "turn enforce on", "put dev back to shadow", "turn RBAC off on qa", or asks what mode dev or qa is in.
---

🔀 Switch a namespace's RBAC enforcement mode. It isn't an env var: it's one `rules` row (`_EQN_security_config`) in the namespace's database, written through graph-manager's audited `SecurityService`.

`F=~/.claude/skills/rbac-flip/scripts/flip.sh`

```bash
$F status [dev|qa]   # read only
$F on     [dev|qa]   # enforce
$F off    [dev|qa]   # shadow
```

Namespace defaults to `dev`. The script refuses anything but dev and qa. Never edit it to reach demo or prod.

## Steps

1. **Status first.** Run `$F status <ns>` and say what it's in now. If it's already where I asked, say so and stop.
2. **Switching is my call, every time.** `status` runs freely. `on` and `off` change a shared environment, so run them only when I've asked for that switch in this message ("turn it on on dev", "flip dev off"). A switch earlier in the session doesn't cover a later one.
3. **Before `on`, one line of warning:** in enforce, any write or read without a matching rule is refused rather than logged, so people on that namespace may see refusals. Offer a Postie heads-up to #rbacgbacdev (`C0CB4EKSHDW`); don't send it unless I say so.
4. **Run it** and report the `before -> after` line.
5. **Note it** in today's daily note under the tasks: `- 🔀 <ns> RBAC <before> → <after> at HH:MM`.

## Notes

- Switching back always works: the write bypasses the engine's gate, so enforce can't lock you out.
- The engine reads the mode on each request, so it takes effect straight away. Rows written while in enforce stay as they are after switching back.
- If the script prints "no result", gcloud auth has expired: ask me to run `! gcloud auth login`.
- A missing mode row means **enforce**, not shadow.
