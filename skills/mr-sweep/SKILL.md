---
name: mr-sweep
description: Pick up the merge requests people have posted in the #collective-mrs Slack channel since the last sweep, review them with /review-mr, and post each review with its verdict, without opening collie and without holding anyone's merge. Filters by author and repo. Use when the user types /mr-sweep, or asks to review what's been posted in collective-mrs, sweep the MR channel, or pick up new MRs from Slack.
argument-hint: "[--round <token>] [all] [--author a,b] [--rest N] [--first a,b] [--repo r,s] [--days N] [--cap N] [--no-post] [MR link...]"
---

🧑‍🌾 **Mr. Sweep**: *Collie rounds them up. Mr. Sweep sees them through.* `mr-sweep` reads as Mr. Sweep, the shepherd who directs collie, the sheepdog.

People post their MRs in **#collective-mrs** (`C0AKFUXG80J`, private). This reads what's new there, keeps what's worth my review, reviews it with `/review-mr` and **posts each review as me**. The verdict is applied as graded:
- **APPROVE** approves the MR.
- **CHANGES** requests changes, which blocks the merge until they're addressed.
- **COMMENTS** leaves it free to merge.

There is **never a review hold**. Nobody's merge is blocked while a review is in progress, only by a CHANGES verdict once it's posted.

Collie can't do this part itself, because only a Claude session can read Slack. Shell does the filtering; you do the choosing and the reviewing.

## Arguments

| Argument | Effect |
|---|---|
| *(none)* | MRs where I'm a requested reviewer, or where the post mentions me |
| `all` | every open MR that survives the filters, whether or not I'm a reviewer |
| `--author lee,ryan` | only MRs by these people: a case-insensitive prefix of the Slack poster's name or the GitLab author |
| `--rest 5` | with `--author`, also take 1 in 5 of everyone else's MRs instead of none. The pick is fixed by the MR's link, so a bump never changes it |
| `--first steve` | these authors' MRs go ahead of everything else, the priority room and re-reviews included (see step 2) |
| `--repo graph-manager,frontend` | only MRs in these repos (the project's last path segment) |
| `--days N` | read N days back instead of only what's new since the last sweep |
| `--cap N` | at most N reviews this run (default 10); the rest are listed, not dropped |
| `--no-post` | write the drafts but don't post them; they show as `P` in collie for me to post |
| MR links | skip Slack and review exactly these links: go straight to step 4 |

They combine: `/mr-sweep all --author lee --repo graph-manager` takes every new graph-manager MR from Lee.

The `/muster` timer runs `all --first steve,ryan,paddy` every 30 minutes: every MR, with Steve Church's, Ryan Wilson's and Paddy McDermott's ahead of all else.

## 0. On a timer, the gate comes first

When the prompt carries `--round <token>` (a `/muster` timer), run this before anything else:

```bash
python3 ~/.claude/skills/muster/scripts/round.py gate mr-sweep <token>
```

Only `go` carries on. On `superseded`, a newer `/muster` owns the rounds: `CronDelete` every job in this session whose prompt carries that token, reply with the single line `📯 superseded by a newer /muster: timers here removed`, and stop. Run by hand, with no `--round`, skip this.

## 1. Read the channel

```bash
S=~/.claude/skills/mr-sweep/scripts
python3 $S/state.py oldest              # or: state.py oldest --days N
```

That prints the Slack timestamp to read from. By default it's the last sweep, or the start of today on a first run. Never go further back unless `--days` was given.

Read `#collective-mrs` with `slack_read_channel` (`channel_id: C0AKFUXG80J`, `oldest: <that ts>`, `limit: 100`, `response_format: detailed`). Follow `cursor` until there are no more pages. Save every page's `messages` text, concatenated and unchanged, to `<scratchpad>/mr-sweep/channel.txt`.

**A quiet run stops early.** If nothing is new in either room, run the re-review check (step 2) on its own. If its `selected` is empty too, write the heartbeat (step 9), reply with the single line `🧑‍🌾 Mr. Sweep: nothing new` and stop: no shortlist, no page document, no notification, and don't save state. Most sweeps on a timer are quiet, and this keeps each one small.

### The priority room, read first

For now, MRs posted in **#rbacgbacdev** (`C0CB4EKSHDW`, the RBAC/GBAC room) are reviewed before anything in #collective-mrs. Read it the same way, from its own place, and save it to `<scratchpad>/mr-sweep/priority.txt`:

```bash
python3 $S/state.py oldest --channel C0CB4EKSHDW
```

The room is mostly Jira notices and chat. Only messages that link a GitLab MR matter, including posts forwarded from #collective-mrs. Remove this section when the RBAC/GBAC push is over.

## 2. Pick out the candidates

**With `--first`, those authors go first.** Before anything below, run each room and the re-review check with `--author <the --first names>` (no `--rest`) and the full cap, and claim what each selects (step 4), so they take the first places. The steps below then run with the cap that's left, and skip the claimed MRs as "review in progress". Don't save state from this pass; the normal pass below sets it. With no cap left, still run the normal pass with `--cap 0`, so its `resume_ts` keeps everything else for next time.

Run the priority room first. Claim its `selected` straight away (step 4), then run #collective-mrs with the cap that's left, so the priority room's MRs take the first places and the claims stop either list picking an MR twice:

```bash
python3 $S/candidates.py <scratchpad>/mr-sweep/priority.txt [--mode all] [--author ...] [--rest N] [--repo ...] [--cap N] > <scratchpad>/mr-sweep/priority.json
python3 $S/state.py claim <priority selected urls>
python3 $S/candidates.py <scratchpad>/mr-sweep/channel.txt [--mode all] [--author ...] [--rest N] [--repo ...] --cap <N minus priority selected> > <scratchpad>/mr-sweep/candidates.json
```

If the priority room fills the cap, skip the second run; #collective-mrs keeps its place and is read again next time. Pass `--mode all` only when the argument `all` was given. The script removes duplicate links, so a bump counts once. It checks each MR against GitLab and against my existing drafts, and drops anything that is:
- struck through in Slack
- a Review Bot template update
- not open
- a draft MR
- mine
- already approved by me
- already drafted
- outside the filters (or, with `--rest`, outside the 1 in N kept from everyone else)

### Re-reviews: MRs that changed since my review

Every sweep also looks for open MRs I've reviewed that have changed since and that I haven't approved (or whose approval dropped when they changed, which leaves them as stuck as a block). Re-reviews ignore `--author` and `--rest`: an MR I've reviewed is seen through whoever wrote it, since a CHANGES verdict of mine blocks it until I look again. `--first` still puts its authors' re-reviews first. This comes from GitLab, not from Slack, so it runs even when neither room has anything new:

```bash
python3 $S/rereview.py [--repo ...] --out <scratchpad>/rereview > <scratchpad>/mr-sweep/rereview.json
```

It compares what each MR changes now against what it changed when I last commented, each against its own base. A rebase that changes nothing is left alone; new commits, an amend or a force-push come back. Each `selected` row carries the version I reviewed and the current one, and `--out` saves both versions' diffs.

They share the cap: priority-room MRs first, then re-reviews (MRs someone has asked for a re-review of first, then RBAC/GBAC ones), then #collective-mrs. Claim them the same way. A re-review reads only what changed between the two versions, checks each of my earlier comments for whether it was addressed, and is graded on the standards like any review: if what blocked is fixed and nothing new blocks, it approves. When the summary lists an earlier blocking comment as fixed, it says "(was blocking)", never "(blocking", which `post-and-finish.sh` reads as a live block and refuses to post an approval over. Its draft goes under today's date; if that name is taken (a same-day re-review), add `-rereview` before `.md`.

**A re-review is seen through by whoever did the first one.** Run the routing (step 4) on it like any MR, with two differences. The voice is the one that signed my earlier draft, so the author hears from the same Sweep both times: `python3 $S/voice.py earlier <repo> <iid>` (`none` means route as usual). The consults are judged on what changed since that review, not the whole MR. A Dr. Sweep lead or a Prof. consult on a re-review counts toward the round's ten test-running reviews like any other; one that misses the cut waits for the next round, ahead of new MRs. Its Slack reply goes in the thread that asked for the re-review if there is one, otherwise in the original post's thread.

## 3. Show the shortlist

Show the `selected` rows, one line each: `repo!iid`, the title, who posted it, and whether I'm a reviewer. Then list `over_cap` the same way, and give a count of `skipped` grouped by reason. If `selected` is empty, say so, save state (step 6) and stop.

## 4. Review, without holds

First claim the selected MRs, so a sweep that fires while these reviews are still running (on `/loop`, the next one usually will) skips them instead of reviewing them twice:

```bash
python3 $S/state.py claim <url> <url> ...
```

Run `/review-mr --no-hold <url> <url> ...` with the selected links (or the links given as arguments). For more than one link it follows its own "Several MRs at once" flow: overlap groups, one agent per group in parallel, a draft per MR. Take its report, then carry on here instead of waiting for me to say "post". For this sweep, the request to post has already been given.

**Pick the Sweep for each MR.** Before starting the reviews, run `~/.claude/skills/sweep/SKILL.md` steps 1 to 4 on every selected MR, including its cap of ten test-running reviews per round (the rest are released from their claim and wait for the next round). Granny's 1-in-5 school day is fixed by the MR's link, never a fresh roll: `python3 $S/voice.py school-day <url>`. Name the lead, any consults and the voice in the shortlist (`🧑‍⚕️ Dr. + 👮`, `🧑‍🌾 Mr. + 🧑‍🏫`, `👵 Granny voice`).

Each MR's review agent follows the lead's steps 1 and 2 with the consults' extras added, and writes the review in the signing persona's words: their opening line, their sign-off and their notes file (`patients.md`, `grandchildren.md`, `class-list.md`, `suspects.md`) for the tone line. When the voice isn't Mr. Sweep's, the agent also writes that persona's Slack reply from their step 4 template, filled in for this MR, adding `(👮 Sergeant Sweep called in)` or `(🧑‍🏫 Prof. Sweep called in)` after the MR link when they were, and returns it with the draft. Mr. Sweep's own reviews get no Slack text from the agent; `slack_reply.py` writes his.

Everything else (no hold, posting, Slack replies, the log) stays this round's. Where a persona's skill says "show it, then post on my word", the round's step 5 applies instead: the request to post has already been given.

## 5. Post each review

Unless `--no-post` was given, post the drafts one MR at a time, in the order the reviews finished. Sign each draft first, so the author knows an agent wrote it. `sign.py` only signs Mr. Sweep's drafts; one another Sweep has signed is left as it is, so it's safe to run on every draft:

```bash
python3 $S/sign.py <draft.md>
bash ~/.claude/skills/review-mr/scripts/post-and-finish.sh <group/project> <iid> <draft.md>
```

`sign.py` opens the summary note with his line, *🧑‍🌾 **Mr. Sweep has been round the flock.** Collie brought this one in, so I've had a good look over it.*, and closes it with his sign-off, *🧑‍🌾 Reviewed by Mr. Sweep, collie's shepherd: Stephen's review agent, working to his review standards. Reply here and he'll see it.* The summary note posts once per MR. It's safe to run twice. With `--no-post`, don't sign: I'll be posting those myself.

`<group/project>` is the MR's full project path, e.g. `whitedotspace/collective-os/services/graph-manager`. The script refuses to post if:
- the draft's `Verdict:` line disagrees with its `(blocking` marks
- the verdict is APPROVE on a draft MR

It publishes all or nothing, checks every inline comment landed on its line, and only then applies the verdict. A failure on one MR leaves that draft unposted, so collie shows it as `P` with nothing half-published. Carry on with the rest. Never retry a failed post by hand in this run. Say what it printed.

If the MR merged or closed while it was being reviewed, the script still posts the comments, skips the verdict and says `verdict ... not applied: the MR is merged`. That review is done: log it as `posted`, with that line as its `note`, so it never lands under "Needs you".

## 5b. Reply in the Slack threads

Once every review is posted, tell the authors where they asked. Write the run's `reviews` list (the same rows logged in step 7) to `<scratchpad>/mr-sweep/reviews.json`, then:

```bash
python3 $S/slack_reply.py <scratchpad>/mr-sweep/channel.txt <scratchpad>/mr-sweep/reviews.json
```

It matches each posted review to the newest channel post that links its MR, so a bump gets the reply. **Whoever signed the review answers, in their own words.** Mr. Sweep's reviews on a post share one reply, his opening line, a line per MR (naming any consult he called in) and his sign-off. Every other voice replies once per MR with the `slack` text its agent wrote, so Dr. Sweep's diagnosis, Granny's biscuits, the Prof.'s grade and the Sergeant's charge sheet each reach the thread intact. A persona review with no `slack` text falls back to a line in Mr. Sweep's reply and is listed under `fallback`: say so in the report. Send each reply with `slack_send_message` (`channel_id: C0AKFUXG80J`, `thread_ts`, `message: text`), in the order given. It covers every posted verdict: approved, changes requested and comments. A review that failed to post gets no reply.

Then do the same for the priority room, with `priority.txt`, and send its replies with `channel_id: C0CB4EKSHDW`. An MR posted in both rooms gets a reply in each, so the RBAC/GBAC room can see it's done without going to #collective-mrs. A post forwarded into the room has its own thread there; reply to that.

For a run given MR links, read the channel with `--days 3` first, so the script can find the posts. Any MR it lists as `unmatched` was never posted in the channel, and gets no reply. With `--no-post`, skip this step.

## 6. Save state and report

```bash
python3 $S/state.py set <resume_ts from candidates.json>
python3 $S/state.py set <resume_ts from priority.json> --channel C0CB4EKSHDW
```

Set each room only if that room was read this run.

Then release this run's claims with `python3 $S/state.py release <url> ...`, posted or not. A failed post still has its draft, so it's skipped as already drafted. A claim left behind by a run that died lapses after two hours.

Save it after posting, so a run that fails part way reads the same messages again next time. Don't save it for a run made with only MR links, since that run never read Slack.

Open the report with `🧑‍🌾 Mr. Sweep` and one line on what this run did, e.g. "🧑‍🌾 Mr. Sweep: 3 reviewed, 2 approved, 1 changes requested". Then report one line per MR: who signed it (and any consults), `repo!iid` with its link, the verdict, the number of comments, and **posted**, **not posted** (with the reason), or **draft only** (with `--no-post`). Add "school day" when the dice put Granny on it. After that, list what's still over the cap, which the next run picks up.

## 7. Log it to the sweep page

Every run that read new messages writes one document, even if nothing in them was worth reviewing, to the **MR Sweep** page (https://claude.ai/artifact/GnAtN8G71nMrdui5DqjUex). That page is how I see what happened when I'm away from the terminal. Use `ArtifactData` `set` with `collection: "sweeps"`, `doc_id: "s<newest_ts with the dot removed>"` (or `s<unix seconds now>` for a links-only run), and no `if_version`, since it's always a new document:

```json
{
  "at": "<ISO 8601 time of this run, with offset>",
  "args": "<the arguments as typed, e.g. all --author lee>",
  "reviews": [
    {"repo": "graph-manager", "iid": 836, "url": "<MR link>", "title": "<title>", "author": "<gitlab username>",
     "verdict": "APPROVE|CHANGES|COMMENTS", "comments": 2, "status": "posted|not_posted|draft_only",
     "lead": "mr|dr", "voice": "mr|dr|granny", "consults": ["sergeant", "prof"], "school_day": false,
     "note": "<what post-and-finish.sh printed, only when not_posted>"}
  ],
  "over_cap": [{"repo": "...", "iid": 0, "url": "..."}],
  "skipped": {"merged": 5, "struck through in Slack": 1}
}
```

`skipped` counts `candidates.json`'s skipped rows by `skip_reason`. The same rows, each with its `slack` text added, are what step 5b reads; leave `slack` out of the page document. **Write the document as soon as the first review is posted, and update it after each one after that**, using `update` with `if_version` from the previous write and the whole `reviews` list. That way the page shows each MR as it lands, rather than only when the slowest review finishes. A failed post is recorded as `not_posted` with its reason. The page lists those under "Needs you". Once I've posted one from collie, set its `status` to `posted` in that sweep's document, so it drops off the list.

## 8. Notify in herdr

When this run posted at least one review, or one failed to post, show **one** herdr notification. It appears inside the terminal, not as a macOS desktop notification:

```bash
command -v herdr >/dev/null && herdr notification show "🧹 Mr. Sweep" --body "<one line, failures first>" --position top-right --sound none
```

For example, the body could be `approved graph-manager!836, changes on engine!1130 · 1 not posted, needs you`. Keep it under 200 characters, with no markdown. A run where nothing happened shows nothing. Never use `PushNotification`: desktop notifications are off.

## 9. Heartbeat

Every run on a timer that got past the gate, quiet ones included, writes one heartbeat. Send it alongside the run's last tool call, as a parallel call in the same message, never as a round trip of its own, since each round trip re-reads the whole session. On a quiet run, that's the message with the re-review check. It's one `ArtifactData` `set` on the **MR Sweep** page: `collection: "beats"`, `doc_id: "b<unix seconds now>"`, no `if_version`, data `{"at": "<ISO 8601 with offset>", "outcome": "<nothing new, or this run's one-line summary>"}`. The page's last-run and next-run line reads it, along with the schedule `/muster` records, so it always says when Mr. Sweep last ran even after a quiet hour. A run typed by hand writes one too.

## On a timer

`/muster` runs it every 15 minutes in working hours, as `all --author steve,ryan,paddy --rest 5 --first steve`. `/loop 1h /mr-sweep` does the same by hand in a session left open; anything tighter mostly buys quiet runs. Each run only sees what's new, and the cap keeps a big bump from turning into twenty reviews at once.
