import unittest

from sign import FOOTER, OPENER, sign

DRAFT = """# Review: graph-manager!836 (not posted)

Verdict: APPROVE

---

## Summary note

Nice one.

---

## Inline: `CHANGELOG.md:12`, chat-app entry

**Changelog version (NAB)**
"""


class SignTest(unittest.TestCase):
    def test_footer_closes_the_summary_note_not_the_inline_comment(self):
        signed = sign(DRAFT)
        summary, inline = signed.split("## Inline:")
        self.assertIn(f"Nice one.\n\n{FOOTER}\n", summary)
        self.assertNotIn(FOOTER, inline)

    def test_signing_twice_leaves_one_footer_and_one_opener(self):
        twice = sign(sign(DRAFT))
        self.assertEqual(twice.count(FOOTER), 1)
        self.assertEqual(twice.count(OPENER), 1)
        self.assertEqual(twice, sign(DRAFT))

    def test_the_opener_starts_the_summary_note(self):
        self.assertIn(f"## Summary note\n\n{OPENER}\n\nNice one.", sign(DRAFT))

    def test_a_draft_signed_by_another_sweep_is_left_alone(self):
        granny = DRAFT.replace("Nice one.", "Nice one.\n\n👵 _Reviewed by Granny Sweep, Mr. Sweep's granny_")
        self.assertEqual(sign(granny), granny)

    def test_a_summary_only_review_is_signed_at_the_end(self):
        summary_only = DRAFT.split("\n---\n\n## Inline:")[0] + "\n"
        self.assertTrue(sign(summary_only).rstrip().endswith(FOOTER))


if __name__ == "__main__":
    unittest.main()
