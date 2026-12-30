import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import outage_state as o

H = 3600


class T(unittest.TestCase):
    def test_gate_normal_when_not_blocked(self):
        self.assertEqual(o.decide_gate(10000, 10000 - 30 * 60, {"lastAttemptEpoch": 10000 - 600}), (False, 30))

    def test_gate_skips_when_blocked_and_recent_attempt(self):
        now = 100000
        self.assertEqual(o.decide_gate(now, now - 2 * H, {"lastAttemptEpoch": now - 600})[0], True)
        self.assertEqual(o.decide_gate(now, now - 2 * H, {"lastAttemptEpoch": now - 56 * 60})[0], False)  # час прошёл: пробуем
        self.assertEqual(o.decide_gate(now, now - 2 * H, {})[0], False)                                   # попыток не было

    def test_gate_no_heartbeat_not_skipped_without_attempt(self):
        self.assertEqual(o.decide_gate(100000, 0, {}), (False, 99999))

    def test_record_alert_once_then_every_6h(self):
        now = 1_000_000
        att, alert = o.decide_record(now, now - 30 * 60, {})
        self.assertFalse(alert)                                    # простой < 60 мин: письма нет
        att, alert = o.decide_record(now, now - 61 * 60, att)
        self.assertTrue(alert); self.assertEqual(att["alertedAt"], now)
        att2, alert2 = o.decide_record(now + H, now - 2 * H, att)
        self.assertFalse(alert2); self.assertEqual(att2["alertedAt"], now)   # через час писать не надо
        att3, alert3 = o.decide_record(now + 6 * H, now - 7 * H, att2)
        self.assertTrue(alert3)                                              # через 6 часов повтор

    def test_success_clears_state_by_design(self):
        # heartbeat.py пересоздаёт ветку (git init): attempt.json исчезает, письма начнутся заново со следующего простоя
        self.assertEqual(o.decide_record(100, 100 - 3700, {})[1], True)


if __name__ == "__main__":
    unittest.main()
