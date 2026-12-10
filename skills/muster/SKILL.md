---
name: muster
description: Start Stephen's background rounds in this session: Mr. Sweep (reviews every MR, Steve's, Ryan's and Paddy's first, every 30 minutes in working hours), the Drover (drives his own MRs home, every 30 minutes in working hours, plus a ticket sweep at 08:40 and 17:05 that moves or flags tickets left in the wrong status), Wee Standie (posts his standup, weekdays at 08:47), the Warden's morning round (chases yesterday's asks, checking GitLab first, weekdays at 09:30), the Warden's flip report (what enforce did to dev, from the audit log, weekdays at 15:30), the washup (writes his end of day, weekdays at 16:02), the Warden's report (RBAC/GBAC end of day to #rbacgbacdev, weekdays at 16:15) and tomorrow's plan (weekdays at 16:32). Safe to run any time, in any session; the newest muster takes the rounds over and older sessions' timers switch themselves off. Use when the user types /muster, or asks to start, restart or kick off the sweep and the drover, or his loops, rounds or standup.
argument-hint: "[--renew <token>]"
---

📯 **Muster** puts the rounds on their timers in this session, and takes them over from any other session.

`R=~/.claude/skills/muster/scripts/round.py`

## Who owns the rounds

The last `/muster` to run owns them. It makes a fresh token, and every timer it sets carries that token as `--round <token>`. When a timer fires, the round's first step is `python3 $R gate <round> <token>`:
- `go`: run it.
- `superseded`: a newer `/muster` ran somewhere else. Delete every job in this session whose prompt carries this token (`CronList`, then `CronDelete`), reply with the single line `📯 superseded by a newer /muster: timers here removed`, and stop. Post nothing.
- `done`: today's is already written (washup and plan only). Reply with one line saying so, and stop.

So running `/muster` again, here or in a fresh session, never doubles a post: the old session's timers go quiet the next time they fire. A round typed by hand, with no `--round`, skips the gate and always runs.

## Steps

0. **A renewal checks first.** If this run is `/muster --renew <token>` (the timer from step 4), run `python3 $R gate muster <token>`. On `superseded`, do as above and stop. On `go`, carry on.
1. Make the token: `T=$(python3 $R new)`.
2. Run `CronList`. Delete with `CronDelete` every job in this session whose prompt starts with one of the rounds below (`/mr-sweep`, `/drover`, `/wee-standie`, `/warden`, `/washup`, `/workplan day for the next working day`) or with `/muster`. Muster always rebuilds them fresh, so their 7-day expiry starts again.
3. Run `CronCreate` with `recurring: true` for each round, with `<T>` replaced by the token:

   | Round | cron | prompt |
   |---|---|---|
   | Mr. Sweep | `7,37 9-17 * * 1-5` | `/mr-sweep --round <T> all --first steve,ryan,paddy` |
   | The Drover | `22,52 9-17 * * 1-5` | `/drover --round <T>` |
   | Ticket sweep, morning | `40 8 * * 1-5` | `/drover --tickets --round <T>` |
   | Ticket sweep, evening | `5 17 * * 1-5` | `/drover --tickets --round <T>` |
   | Wee Standie | `47 8 * * 1-5` | `/wee-standie --post --round <T>` |
   | Warden's morning round | `30 9 * * 1-5` | `/warden --morning --round <T>` |
   | Warden's flip report | `30 15 * * 1-5` | `/warden --flip --round <T>` |
   | Washup | `2 16 * * 1-5` | `/washup --round <T>` |
   | Warden's report | `15 16 * * 1-5` | `/warden --round <T>` |
   | Tomorrow's plan | `32 16 * * 1-5` | `/workplan day for the next working day --round <T> (tomorrow, or Monday when today is Friday): use that day's calendar, carry over what today's washup put under Carried into tomorrow, and keep building against the M1 label on COS-3789` |

   **The morning round runs here, not in the cloud (from 17 Nov),** because it has to check GitLab with `glab` before chasing anyone about an MR. It only gates on the token: the Warden skill itself stops a second round on the same day.

   **The 16:15 report runs here too (from 10 Dec),** not as its old cloud routine (`trig_019BRuNTxoH7af6g9X7LwwFC`), which stays switched off so the room never gets two. Muster used to cover only the morning round, so pausing the cloud routine on 7 Dec stopped the report with nothing to say so. Like the morning round it only gates on the token: the Warden skill itself refuses a second report on the same day.

   **The flip report runs at 15:30 (from 10 Dec):** the Warden's special report on what enforce is doing to dev, read from the audit log through the Turnkey's script, so it needs gcloud auth on this laptop. When that has expired it posts nothing and leaves a line in the daily note.

   **Mr. Sweep takes every MR (from 30 Nov).** It reviews all of them, with Steve Church's, Ryan Wilson's and Paddy McDermott's first, ahead of everything, the RBAC/GBAC room included. Running every 30 minutes instead of every 15 keeps the cost down while the 1 in 5 cut is gone.

   The minutes are off the hour so none of them fire together. Mr. Sweep and the Drover both run every 30 minutes (from 30 Nov, at Stephen's ask), fifteen minutes apart so they never fire together, weekdays 09:00 to 17:59 only: overnight and weekend runs were nearly all quiet, and still cost a full read of the session each time.
   A hand-made `/loop` of Mr. Sweep or the Drover carries no token, so nothing switches it off. If one is running in another session, say so and ask Stephen to stop it there.
4. **Book the renewal.** One `CronCreate` with `recurring: false`, prompt `/muster --renew <T>`, pinned to 6 days from now at 08:23 (`23 8 <dom> <month> *`). It rebuilds everything a day before anything expires and books the next one, as long as this session still owns the rounds.
5. **Record the schedule on the pages.** The scheduler fires each job a fixed number of minutes after its cron slot, and `CronCreate` reports the job's real next run. For each round, the offset is that next run minus the slot it belongs to (e.g. slot 14:22, next run 14:23: offset 1). Write one `ArtifactData` `set` to each page, `collection: "schedule"`, `doc_id: "m<unix seconds now>"`, no `if_version`:
   - Mr. Sweep (https://claude.ai/artifact/GnAtN8G71nMrdui5DqjUex): `{"at": "<ISO now>", "minutes": [7, 37], "hours": [9, 17], "days": [1, 5], "offset_min": <its offset>, "renew_at": "<ISO of the renewal>"}`
   - The Drover (https://claude.ai/artifact/LRdFyqdp2Ee5t6R3GcXFNf): `{"at": "<ISO now>", "minutes": [22, 52], "hours": [9, 17], "days": [1, 5], "offset_min": <its offset>, "renew_at": "<ISO of the renewal>"}`

   Each page works out its next run from the newest schedule, and flags a missed run when a slot passes with no heartbeat.
6. Report in eleven lines: what was started and when each next fires. Add one line saying when the renewal fires, and that everything stops if the session closes, so run `/muster` again in a new session.

Don't run any round now; the timers fire them.

Keep this session for the rounds only, and start it fresh each morning (open a new one and `/muster`; yesterday's switches itself off). Every round re-reads the whole session, so one left open all week makes each run several times dearer than the same run in a fresh one.
