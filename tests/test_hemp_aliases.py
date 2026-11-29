import unittest
from types import SimpleNamespace

from handlers.hemp import _is_text_alias


class HempChatAliasTests(unittest.TestCase):
    def test_actions_match_plain_chat_words(self):
        aliases = (
            "сбор",
            "посадить",
            "урожай",
            "продать",
            "скрутить",
            "хапнуть",
            "хапнуть с бонга",
        )
        for alias in aliases:
            with self.subTest(alias=alias):
                matches = _is_text_alias(alias)
                self.assertTrue(matches(SimpleNamespace(text=f" {alias.upper()}! ")))

    def test_action_words_must_match_the_whole_message(self):
        matches = _is_text_alias("сбор")
        self.assertFalse(matches(SimpleNamespace(text="сбор урожая")))
        self.assertFalse(matches(SimpleNamespace(text=None)))


if __name__ == "__main__":
    unittest.main()
