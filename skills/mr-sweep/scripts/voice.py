#!/usr/bin/env python3
"""Who signs a review: Granny's school-day pick, and which Sweep signed an earlier draft.

Usage:
  voice.py school-day <MR link>     prints "school day" or "no"
  voice.py earlier <repo> <iid>     prints the voice that signed my newest draft for that MR

The school day is fixed by the MR's link, so a re-review, a bump or a second sweep of the
same MR always gets the same answer, and the author never sees the voice flip between rounds.
"""
import os, sys
from pathlib import Path

from candidates import DRAFT_NAME, REVIEWS_DIR, in_sample

SCHOOL_DAY_EVERY = 5

# Each persona's sign-off, as its SKILL.md writes it at the end of the summary note.
SIGNATURES = {
    "granny": "Reviewed by Granny Sweep",
    "dr": "Reviewed by Dr. Sweep",
    "sergeant": "Reviewed by Sergeant Sweep",
    "prof": "Marked by Prof. Sweep",
    "mr": "Reviewed by Mr. Sweep",
}


def school_day(url):
    return in_sample(url, SCHOOL_DAY_EVERY)


def signed_by(text):
    """The voice whose sign-off is in a draft, or None for an unsigned one."""
    return next((voice for voice, mark in SIGNATURES.items() if mark in text), None)


def earlier_voice(repo, iid, directory=REVIEWS_DIR):
    """The voice of my newest signed draft for this MR, or None if there isn't one."""
    try:
        names = sorted(os.listdir(directory), reverse=True)
    except FileNotFoundError:
        return None
    for name in names:
        m = DRAFT_NAME.match(name)
        if m and m[1] == repo and int(m[2]) == int(iid):
            if voice := signed_by((Path(directory) / name).read_text()):
                return voice
    return None


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    if cmd == "school-day":
        print("school day" if school_day(rest[0]) else "no")
    elif cmd == "earlier":
        print(earlier_voice(rest[0], rest[1]) or "none")
    else:
        sys.exit(f"unknown command: {cmd}")
