import tempfile, unittest
from pathlib import Path

from voice import earlier_voice, school_day, signed_by

CE = "https://gitlab.com/whitedotspace/collective-engine/-/merge_requests"


class VoiceTest(unittest.TestCase):
    def test_the_school_day_is_the_same_for_a_link_every_time(self):
        picks = [school_day(f"{CE}/{i}") for i in range(200)]
        self.assertEqual(picks, [school_day(f"{CE}/{i}") for i in range(200)])
        self.assertTrue(20 <= sum(picks) <= 60)

    def test_signed_by_reads_each_sign_off(self):
        self.assertEqual(signed_by("...\n👵 _Reviewed by Granny Sweep, Mr. Sweep's granny_"), "granny")
        self.assertEqual(signed_by("🧑‍🏫 _Marked by Prof. Sweep, ..._"), "prof")
        self.assertEqual(signed_by("🧑‍🌾 *Reviewed by Mr. Sweep, collie's shepherd*"), "mr")
        self.assertIsNone(signed_by("an unsigned draft"))

    def test_earlier_voice_takes_the_newest_signed_draft(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "2026-11-01-collective-engine-998.md").write_text("Reviewed by Mr. Sweep")
            Path(d, "2026-11-03-collective-engine-998.md").write_text("Reviewed by Dr. Sweep")
            Path(d, "2026-11-04-collective-engine-998-rereview.md").write_text("not signed yet")
            Path(d, "2026-11-05-collective-engine-999.md").write_text("Reviewed by Granny Sweep")
            self.assertEqual(earlier_voice("collective-engine", 998, d), "dr")
            self.assertIsNone(earlier_voice("collective-engine", 1000, d))


if __name__ == "__main__":
    unittest.main()
