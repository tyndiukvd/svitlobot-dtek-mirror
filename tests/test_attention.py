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


if __name__ == "__main__":
    unittest.main()
