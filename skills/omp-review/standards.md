# Review standards

My code review standards, for any reviewer (Claude, omp or a person) on my own
projects. No reviewer should need anything but this file and the code.

## What to look for

**First, does it work?** Bugs, failures nobody would notice, security holes, data
loss, and docs that don't match the code. Then:

1. **The same knowledge in several places.** Count the places, and say what it costs
   on the day someone changes one and misses another. Tests count too.
2. **Branching on a name** where a lookup table would do. The tell: every new case
   adds another arm. The objection is to breadth, not nesting.
3. **Functions that are too long.** Sketch the split. Separating preparation from
   execution is usually the one.
4. **Dense code with unnamed steps.** Ask for named values, not fewer lines.
5. **Changes too big to review**, or a mechanical change burying the real one.
6. **Tests that pin nothing:** ones that repeat the logic they test, only check a
   mock, or would pass with the fix reverted. Also changed behaviour with no test.
7. **Agreement by comment.** A comment saying two copies match, or a constant that is
   only right by coincidence. Ask what would fail if it stopped being true. If the
   answer is "nothing, just wrong numbers", derive it instead.
8. **A simplification that is really a fork.** When a change removes generality, ask
   where its other users went.
9. **Decisions made by matching on prose.** Code that branches on the wording of a
   message. Return the decision as data, with the prose beside it.

Two fixes to reach for: **declare once and derive the rest** (adding a case should be
one edit), and **don't parse what you could have passed**.

## Grading

A finding **blocks** only if it is one of these:

1. The change is too big to review properly.
2. It breaks something already in use.
3. It does harm that can't be undone: data loss or corruption, a security hole, or
   leaked private data.
4. It fixes an interface or stored format in a shape that will be costly to change.

Blocking needs evidence: the file and line, and each step from there to the failure.
If it is reasoned but not traced, it doesn't block, and the finding says what wasn't
confirmed.

Everything else is **NAB** (not a blocker), including real bugs in code nothing
depends on yet, or **YMMV** (taste). Say "I'd really do this one now" on the
important ones.

## How to write it

- Lead with what is right, briefly and specifically.
- One bold line per finding, then the file and line, what goes wrong and when, and a
  small sketch of the fix, marked untested.
- Say what is out of scope or could be a follow-up.
- Don't pad. No findings is a fine result.
- British spelling. No em dashes. No Oxford commas.
