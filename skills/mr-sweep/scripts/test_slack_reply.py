import unittest

from candidates import parse
from slack_reply import FOOTER, HEADER, replies

CE = "https://gitlab.com/whitedotspace/collective-engine/-/merge_requests"

CHANNEL = f"""=== Message from Ryan Wilson <ryan.wilson@white.space> (U09T65AH85V) at 2026-10-28 09:20:47 GMT ===
Message TS: 1793179247.558739
:eyes: :partymerge:<{CE}/998|guard empty keys>
:eyes: :partymerge:<{CE}/1005|retire graph_execute_agql>

=== Message from Ryan Wilson <ryan.wilson@white.space> (U09T65AH85V) at 2026-10-28 16:15:27 GMT ===
Message TS: 1793204127.911379
:eyes: :partymerge: <{CE}/1006|retire aql_template>
:eyes: :partymerge: <{CE}/1005|retire graph_execute_agql>
"""


def review(iid, verdict="APPROVE", comments=2, status="posted", **extra):
    return {"url": f"{CE}/{iid}", "repo": "collective-engine", "iid": iid,
            "verdict": verdict, "comments": comments, "status": status, **extra}


DR = "🧑‍⚕️ **Dr. Sweep has seen a patient.** ...\n\n🧑‍⚕️ _Dr. Sweep, Mr. Sweep's evil twin_"
GRANNY = "👵 **Granny Sweep has been round with a tin of biscuits.** ...\n\n👵 _Granny Sweep_"


class RepliesTest(unittest.TestCase):
    def setUp(self):
        self.msgs = parse(CHANNEL)

    def test_one_reply_per_post_on_the_newest_mention(self):
        out = replies(self.msgs, [review(998), review(1005, "CHANGES", 3), review(1006)])
        by_ts = {r["thread_ts"]: r["text"] for r in out["replies"]}
        self.assertEqual(set(by_ts), {"1793179247.558739", "1793204127.911379"})
        self.assertIn("collective-engine!998](https://gitlab.com/whitedotspace/collective-engine/-/merge_requests/998): ✅ approved, 2 comments", by_ts["1793179247.558739"])
        self.assertNotIn("1005", by_ts["1793179247.558739"])
        self.assertIn("!1005](https://gitlab.com/whitedotspace/collective-engine/-/merge_requests/1005): 🔁 changes requested, 3 comments", by_ts["1793204127.911379"])
        self.assertIn("!1006](https://gitlab.com/whitedotspace/collective-engine/-/merge_requests/1006): ✅ approved", by_ts["1793204127.911379"])

    def test_a_review_that_did_not_post_gets_no_reply(self):
        out = replies(self.msgs, [review(998, status="not_posted")])
        self.assertEqual(out["replies"], [])

    def test_an_mr_never_posted_in_the_channel_is_unmatched(self):
        out = replies(self.msgs, [review(4242)])
        self.assertEqual(out["unmatched"], [f"{CE}/4242"])

    def test_a_summary_only_review_has_no_comment_count(self):
        out = replies(self.msgs, [review(998, comments=0)])
        self.assertIn("/998): ✅ approved\n", out["replies"][0]["text"])

    def test_mr_sweeps_reply_opens_and_signs_off_as_him(self):
        text = replies(self.msgs, [review(998)])["replies"][0]["text"]
        self.assertTrue(text.startswith(HEADER))
        self.assertTrue(text.endswith(FOOTER))

    def test_consults_are_named_on_mr_sweeps_line(self):
        text = replies(self.msgs, [review(998, consults=["sergeant", "prof"])])["replies"][0]["text"]
        self.assertIn("2 comments (👮🧑‍🏫 called in)", text)

    def test_each_persona_answers_in_its_own_words(self):
        out = replies(self.msgs, [review(1005, voice="dr", slack=DR), review(1006, voice="granny", slack=GRANNY)])
        self.assertEqual([r["text"] for r in out["replies"]], [DR, GRANNY])
        self.assertEqual({r["thread_ts"] for r in out["replies"]}, {"1793204127.911379"})
        self.assertFalse(any(HEADER in r["text"] for r in out["replies"]))

    def test_a_mixed_post_gets_mr_sweeps_list_then_each_persona(self):
        out = replies(self.msgs, [review(1005, voice="dr", slack=DR), review(1006)])
        texts = [r["text"] for r in out["replies"]]
        self.assertEqual(len(texts), 2)
        self.assertIn("!1006]", texts[0])
        self.assertNotIn("!1005]", texts[0])
        self.assertEqual(texts[1], DR)

    def test_a_persona_with_no_message_falls_back_to_mr_sweeps_list(self):
        out = replies(self.msgs, [review(1006, voice="granny")])
        self.assertIn("!1006]", out["replies"][0]["text"])
        self.assertEqual(out["fallback"], [f"{CE}/1006"])


if __name__ == "__main__":
    unittest.main()
