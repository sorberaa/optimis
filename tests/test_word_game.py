import unittest

from handlers.word_game import (
    WORD_GAME_TARGETS,
    available_words,
    choose_target,
    is_valid_word,
)


class WordGameTests(unittest.TestCase):
    def test_round_uses_a_varied_target_with_enough_possible_words(self):
        target = choose_target()
        self.assertIn(target, WORD_GAME_TARGETS)
        self.assertNotEqual(target, "НАВОЗНИЦА")
        self.assertGreaterEqual(len(available_words(target)), 5)
        self.assertNotEqual(choose_target(target), target)

    def test_guess_must_be_a_known_word_made_from_target_letters(self):
        self.assertTrue(is_valid_word("кот", "КОМПЬЮТЕР"))
        self.assertTrue(is_valid_word("день", "КАЛЕНДАРЬ"))
        self.assertFalse(is_valid_word("кон", "КОМПЬЮТЕР"))
        self.assertFalse(is_valid_word("НЕСЛОВО", "КОМПЬЮТЕР"))


if __name__ == "__main__":
    unittest.main()
