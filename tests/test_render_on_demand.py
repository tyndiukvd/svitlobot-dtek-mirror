import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "render"))
import render_on_demand as od, render, render_images as ri, table

# Эталон имени для графика со получасами и «можливо»; те же значения проверяет JS-тест бота (tests/schedule.test.js).
SLOTS = {str(h): "yes" for h in range(1, 25)}
SLOTS.update({"3": "first", "4": "second", "9": "no", "10": "no", "15": "mfirst", "20": "msecond"})
HALVES = "000010010000000011110000000020000000000200000000"
NAME = "g-2026-12-30-4cf5f25388.png"


class T(unittest.TestCase):
    def test_halves_and_name(self):
        self.assertEqual(ri.halves_of(SLOTS), HALVES)
        self.assertEqual(render.graph_name("2026-12-30", HALVES), NAME)

    def test_jobs(self):
        old = "0" * 48
        jobs = od.build_jobs("2026-12-30", HALVES, old, "30.12 о 09:06")
        self.assertEqual([n for n, _ in jobs], [NAME, render.change_name("2026-12-30", old, HALVES)])
        self.assertEqual(len(od.build_jobs("2026-12-30", HALVES, "", "")), 1)
        self.assertEqual(len(od.build_jobs("2026-12-30", HALVES, HALVES, "")), 1)  # без изменений отключений «Змін» нет

    def test_bad_input(self):
        for args in (("2026-13-01", HALVES, "", ""), ("2026-12-30", "0" * 47, "", ""), ("2026-12-30", HALVES, "x", ""),
                     ("2026-12-30", HALVES, "", "<b>"), ("../../x", HALVES, "", "")):
            with self.assertRaises(ValueError):
                od.build_jobs(*args)

    def test_foot_without_time(self):
        for u in ("", None):
            self.assertEqual(table.foot_text(u), "за даними ДТЕК")
        self.assertEqual(table.foot_text("30.12 о 12:45"), "за даними ДТЕК · оновлено 30.12 о 12:45")


if __name__ == "__main__":
    unittest.main()
