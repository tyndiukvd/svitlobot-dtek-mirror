import json, os, sys, tempfile, unittest
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import fetch, fallback_odu as fb

STATUS = "| [Вінницька область](images/vinnytsia/) | 30.12.2026 10:21:02 | 100 |\n| [Одеська область](images/odesa/) | 30.12.2026 10:21:08 | 100 | 0 | ✅ Без змін |\n"
SLOTS = {str(h): "yes" for h in range(1, 25)}; SLOTS["17"] = SLOTS["18"] = "no"
DOC = {"lastUpdated": "2026-12-30T07:06:15.325Z", "fact": {"data": {"1798581600": {"GPV2.1": SLOTS}}}}


class T(unittest.TestCase):
    def test_status_age(self):
        now = datetime(2026, 12, 30, 8, 31, 8, tzinfo=timezone.utc)  # 10:31:08 Киев
        self.assertAlmostEqual(fb.parse_status_age_min(STATUS, now), 10, delta=0.01)
        self.assertIsNone(fb.parse_status_age_min("| другое |", now))

    def test_label(self):
        self.assertEqual(fb.source_update_label("2026-12-30T07:06:15.325Z"), "30.12.2026 09:06")

    def test_apply_writes_history_once(self):
        with tempfile.TemporaryDirectory() as d:
            fetch.HIST = os.path.join(d, "history")
            self.assertTrue(fb.apply(DOC, "2026-12-30T08:00:00Z"))
            files = os.listdir(fetch.HIST); self.assertEqual(files, ["2026-12-30.json"])
            rev = json.load(open(os.path.join(fetch.HIST, files[0])))["revisions"]
            self.assertEqual(len(rev), 1); self.assertEqual(rev[0]["sourceUpdate"], "30.12.2026 09:06")
            os.utime(os.path.join(fetch.HIST, files[0]), (1, 1))
            self.assertFalse(fb.apply(DOC, "2026-12-30T08:10:00Z"))  # тот же график: без новой ревизии

    def test_bad_doc_rejected(self):
        with self.assertRaises(Exception):
            fb.apply({"lastUpdated": "2026-12-30T07:06:15Z", "fact": {"data": {}}}, "x")


if __name__ == "__main__":
    unittest.main()
