#!/usr/bin/env python3
"""Sign a review draft as Mr. Sweep's, so the author knows an agent wrote it.

Usage: sign.py <draft.md>

Opens the draft's summary note with his line and closes it with his sign-off, so a review he
signs has the same shape as the other Sweeps'. The summary note posts once per MR. Running it
twice leaves one of each. A draft another Sweep has already signed is left as it is.
"""
import sys
from pathlib import Path

from voice import signed_by

FOOTER = (
    "🧑‍🌾 *Reviewed by Mr. Sweep, collie's shepherd: Stephen's review agent, "
    "working to his review standards. Reply here and he'll see it.*"
)
OPENER = "🧑‍🌾 **Mr. Sweep has been round the flock.** Collie brought this one in, so I've had a good look over it."
SUMMARY = "## Summary note"
SEPARATOR = "\n---\n"


def sign(text):
    if signed_by(text) not in (None, "mr"):
        return text
    start = text.index(SUMMARY)
    end = text.find(SEPARATOR, start)
    end = len(text) if end == -1 else end
    body = text[start + len(SUMMARY):end].strip("\n")
    if OPENER not in body:
        body = f"{OPENER}\n\n{body}"
    if FOOTER not in body:
        body = f"{body}\n\n{FOOTER}"
    return text[:start] + f"{SUMMARY}\n\n{body}\n" + text[end:]


if __name__ == "__main__":
    path = Path(sys.argv[1])
    path.write_text(sign(path.read_text()))
    print(f"signed {path.name}")
