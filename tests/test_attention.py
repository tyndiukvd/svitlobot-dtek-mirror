import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import attention as a


class T(unittest.TestCase):
    def test_emergency_true(self):
        for t in ("Екстрені відключення. Плановий графік не діє.",
                  "  Екстрені   відключення\nПлановий графік не діє ",
                  "Через аварійну ситуацію діють екстрені відключення електроенергії."):
            self.assertTrue(a.is_emergency([t]), t)

    def test_no_false_positives(self):
        for t in ("Ми проводимо технічні роботи, графік тимчасово недоступний.",          # початок реального тексту ODU, закінчення умовне
                  "Повідомлено про аварію або масове відключення на ПС, ремонт триває.",   # реальний початок, закінчення умовне
                  "Плановий ремонт мереж у вашому районі 12.01 з 10:00 до 16:00.",
                  "", None):
            self.assertFalse(a.is_emergency([t]), t)

    def test_ended_is_not_emergency(self):
        for t in ("Екстрені відключення скасовано. Знову діє плановий графік.",
                  "Екстрені відключення завершено, графіки відновлено.",
                  "Екстрені відключення більше не діють."):
            self.assertFalse(a.is_emergency([t]), t)

    def test_any_of_several(self):
        self.assertTrue(a.is_emergency(["Технічні роботи", "Екстрені відключення. Плановий графік не діє."]))
        self.assertFalse(a.is_emergency([]))
        self.assertEqual(a.summarize(["  Технічні   роботи  ", ""]), {"texts": ["Технічні роботи"], "emergency": False})

    def test_live_home_banner(self):  # реальный текст главной 30.12.2026
        self.assertTrue(a.is_emergency(["За наказом НЕК Укренерго введені екстрені відключення електроенергії. "
                                        "Графіки відключень при цьому не діють. Будь ласка, розумно споживайте електроенергію."]))

    def test_news_kind_real_titles(self):
        for t, k in (("За командою Укренерго на Одещині введені екстрені відключення", "start"),
                     ("За командою Укренерго введені екстрені відключення в частині Одеського району області", "start"),
                     ("Одеса та Одеський район області повертаються до графіків стабілізаційних відключень після прицільних", "end"),
                     ("Екстрені відключення скасовано", "end"),
                     ("Скасовано екстрені відключення", "end"),
                     ("Енергетики повертають світло в Одеському районі", None),
                     ("Фіксуються масові відключення світла в Одесі та області", None),
                     ("Чому світло можуть вимикати раніше або вмикати пізніше ніж зазначено в графіку", None),
                     (None, None)):
            self.assertEqual(a.news_kind(t), k, t)

    def test_site_notice_unknown_is_not_empty(self):
        self.assertEqual(a.site_notice(None, None), {"home": None, "news": None})
        self.assertEqual(a.site_notice([], []), {"home": {"texts": [], "emergency": False}, "news": []})


if __name__ == "__main__":
    unittest.main()
