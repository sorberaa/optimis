import unittest
from types import SimpleNamespace

from handlers.games import casino_payout, is_casino_text


class CasinoTests(unittest.IsolatedAsyncioTestCase):
    def test_payouts_match_slot_combinations(self):
        self.assertEqual(casino_payout(64, 100), (1000, "ДЖЕКПОТ 777!"))
        for value in (1, 22, 43):
            with self.subTest(value=value):
                self.assertEqual(casino_payout(value, 100), (200, "Выигрышная линия!"))
        self.assertEqual(casino_payout(6, 100), (150, "Два совпадения!"))
        self.assertEqual(casino_payout(6, 101), (151, "Два совпадения!"))
        self.assertEqual(casino_payout(12, 100), (0, "Не повезло!"))

    def test_plain_text_casino_command_is_recognized(self):
        self.assertTrue(is_casino_text(SimpleNamespace(text="казино 250")))
        self.assertTrue(is_casino_text(SimpleNamespace(text=" КАЗИНО   250 ")))
        self.assertFalse(is_casino_text(SimpleNamespace(text="казино")))
        self.assertFalse(is_casino_text(SimpleNamespace(text="казино 250 привет")))


if __name__ == "__main__":
    unittest.main()
