#!/usr/bin/env python3
"""Group a sweep's posted reviews into one Slack thread reply per channel post.

Usage: slack_reply.py <channel.txt> <reviews.json>

<channel.txt> is the saved read of a room. <reviews.json> is the sweep's `reviews` list
(url, repo, iid, verdict, comments, status, voice, consults, slack). Each posted review is matched
to the newest post that links its MR, so a bump gets the reply.

Whoever signed the review answers in their own words. Mr. Sweep's reviews on a post share one
reply, a line per MR. Every other voice (Dr., Granny, Sergeant, Prof.) replies once per MR with
the `slack` message its review agent wrote from that persona's step 4, so each keeps its own
opening line and sign-off. A persona review with no `slack` text falls back to a line in Mr.
Sweep's reply and is listed under `fallback`, so it never goes unanswered.

Prints JSON: `replies`, a list of {thread_ts, text}; `unmatched`, reviews with no post in the
read, which get no reply; and `fallback`.
"""
import json, sys
from pathlib import Path

from candidates import mentions, parse

VERDICTS = {
    "APPROVE": "✅ approved",
    "CHANGES": "🔁 changes requested",
    "COMMENTS": "💬 comments",
}


HEADER = "🧑‍🌾 Mr. Sweep has been through these:"
FOOTER = "🧑‍🌾 _Mr. Sweep, collie's shepherd: Stephen's review agent. Reply here and he'll see it._"
CONSULTS = {"sergeant": "👮", "prof": "🧑‍🏫"}


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def line(review):
    verdict = VERDICTS.get(review["verdict"], review["verdict"].lower())
    detail = f", {plural(review['comments'], 'comment')}" if review.get("comments") else ""
    called = "".join(CONSULTS[c] for c in review.get("consults", []) if c in CONSULTS)
    called = f" ({called} called in)" if called else ""
    return f"• [{review['repo']}!{review['iid']}]({review['url']}): {verdict}{detail}{called}"


def own_words(review):
    return review.get("voice", "mr") != "mr" and bool(review.get("slack", "").strip())


def thread_replies(ts, reviews):
    mine = [r for r in reviews if not own_words(r)]
    out = [{"thread_ts": ts, "text": "\n".join([HEADER, *map(line, mine), "", FOOTER])}] if mine else []
    return out + [{"thread_ts": ts, "text": r["slack"].strip()} for r in reviews if own_words(r)]


def replies(messages, reviews):
    newest_post = {m.url: m.posted_ts for m in mentions(messages)}
    threads, unmatched = {}, []
    fallback = [r["url"] for r in reviews
                if r.get("status") == "posted" and r.get("voice", "mr") != "mr" and not own_words(r)]
    for r in reviews:
        if r.get("status") != "posted":
            continue
        ts = newest_post.get(r["url"])
        if ts is None:
            unmatched.append(r["url"])
        else:
            threads.setdefault(ts, []).append(r)
    out = [reply for ts, rs in sorted(threads.items()) for reply in thread_replies(ts, rs)]
    return {"replies": out, "unmatched": unmatched, "fallback": fallback}


if __name__ == "__main__":
    channel, reviews = sys.argv[1:3]
    result = replies(parse(Path(channel).read_text()), json.loads(Path(reviews).read_text()))
    print(json.dumps(result, indent=2, ensure_ascii=False))
