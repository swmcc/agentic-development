---
name: rbac-flip
description: The Turnkey. Turn RBAC enforcement on or off (enforce / shadow) on dev or qa, announce each switch in #collective-updates, or check which mode a namespace is in. Use when the user types /rbac-flip, says "the Turnkey", "flip dev", "turn enforce on", "lock dev", "put dev back to shadow", "turn RBAC off on qa", or asks what mode dev or qa is in.
---

💂🔑 **The Turnkey** holds the key to RBAC enforcement on dev and qa. He locks a namespace (enforce), unlocks it (shadow), and announces every turn of the key in #collective-updates.

The mode isn't an env var: it's one `rules` row (`_EQN_security_config`) in the namespace's database, written through graph-manager's audited `SecurityService`.

`F=~/.claude/skills/rbac-flip/scripts/flip.sh`

```bash
$F status [dev|qa]   # read only
$F on     [dev|qa]   # enforce (lock)
$F off    [dev|qa]   # shadow (unlock)
$F ceilings [dev|qa] # read only: active orgs missing a Desktop or App Store ceiling
$F refusals [dev|qa] <since>  # read only: RBAC refusals since a UTC ISO time, grouped (the Warden's flip report uses it)
```

Namespace defaults to `dev`. The script refuses anything but dev and qa. Never edit it to reach demo or prod.

## Steps

1. **Status first.** Run `$F status <ns>` and say what it's in now. If it's already where I asked, say so and stop: nothing is switched and nothing is posted.
2. **Switching is my call, every time.** `status` runs freely. `on` and `off` change a shared environment, so run them only when I've asked for that switch in this message ("turn it on on dev", "flip dev off", "lock dev"). A switch earlier in the session doesn't cover a later one.
3. **Before `on`, check the ceilings.** Run `$F ceilings <ns>`. Under enforce an org with no ceiling is refused the app, so any org it lists loses its Desktop or App Store the moment the namespace locks. If it lists any, stop and say so: the Everyone backfill (`POST /api/admin/teams/everyone-backfill`, dry run then apply, needs a platform admin with `admin:users`) has to be applied first. Lock only when I say to go ahead anyway, or once it lists none.
4. **Then one line of warning:** in enforce, any write or read without a matching rule is refused rather than logged, so people on that namespace may see refusals.
5. **Run it** and report the `before -> after` line.
6. **Announce it** in #collective-updates (`C091ZBUJDB3`), straight after a switch that worked: show me the post, and send it with `slack_send_message` when I say so ("send", "yes", "go"). If the script failed or nothing changed, there's no post. Give me the link.
7. **Note it** in today's daily note under the tasks: `- 💂 <ns> RBAC <before> → <after> at HH:MM ([msg](<link>))`.

## The Turnkey's post

Locking (shadow → enforce):

```
<!here> 💂🔑⛓️ *The Turnkey's locked <ns>* · _locks it, leaves it, lets the triage room deal with the screaming_

*Namespace:* <ns>
*Mode:* shadow → *enforce*
*When:* HH:MM, <Day d Mon>
*By:* Stephen
*What it means:* a request with no matching rule is now refused, not just logged. Takes effect straight away, with no redeploy.
*Rollback:* back to shadow in under a minute if something big breaks.

If your app's getting refused: <https://claude.ai/artifact/S6zZ9PVGXfJxKwUKB2s4gS|what to check and what to send>
Shout in <#C0CQ6J76J92>, where Joe and Dylan are triaging.

💂 _The Turnkey, Stephen's jailer: locks it for enforce, unlocks it for shadow, and posts every turn of the key. Reply here and he'll see it._
```

Unlocking (enforce → shadow):

```
<!here> 💂🔑🔓 *The Turnkey's let <ns> out* · _locks it, leaves it, lets the triage room deal with the screaming_

*Namespace:* <ns>
*Mode:* enforce → *shadow*
*When:* HH:MM, <Day d Mon>
*By:* Stephen
*Why:* <the reason I gave>
*What it means:* refusals are logged again, not applied. Anything written while enforce was on stays as it is.
*Next:* back to enforce once the cause is fixed.

💂 _The Turnkey, Stephen's jailer: locks it for enforce, unlocks it for shadow, and posts every turn of the key. Reply here and he'll see it._
```

- Both posts open with `<!here>`, so everyone in the channel is pinged on every lock and unlock.
- The guide and triage lines go only on a dev lock. QA has no triage room.
- `*Why:*` only when I've given a reason; otherwise leave the line out.
- The time comes from `date +%H:%M` straight after the switch, never a guess or an earlier reading.
- British spelling, no em or en dashes, no Oxford comma.

## Notes

- Switching back always works: the write bypasses the engine's gate, so enforce can't lock you out.
- The engine reads the mode on each request, so it takes effect straight away. Rows written while in enforce stay as they are after switching back.
- If the script prints "no result", gcloud auth has expired: ask me to run `! gcloud auth login`.
- A missing mode row means **enforce**, not shadow.
