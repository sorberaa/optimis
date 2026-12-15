import unittest
from types import SimpleNamespace

from handlers.hemp import _is_text_alias, _sell_text_request, router as hemp_router


class HempChatAliasTests(unittest.IsolatedAsyncioTestCase):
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

    def test_sell_text_supports_partial_and_full_amounts(self):
        self.assertEqual(_sell_text_request(SimpleNamespace(text="продать 5")), (True, 5))
        self.assertEqual(_sell_text_request(SimpleNamespace(text="продать все")), (True, None))
        self.assertEqual(_sell_text_request(SimpleNamespace(text="продать всё")), (True, None))
        self.assertEqual(_sell_text_request(SimpleNamespace(text="продать 0")), (True, 0))
        self.assertEqual(_sell_text_request(SimpleNamespace(text="продать 5 листьев")), (False, None))

    async def test_aiogram_route_accepts_mixed_case_messages(self):
        handler = next(
            item for item in hemp_router.message.handlers
            if item.callback.__name__ == "text_collect_hemp"
        )
        for text in ("сбор", "Сбор", "СБОР", " СбОР!! ", "сбор,"):
            with self.subTest(text=text):
                matched, _ = await handler.check(SimpleNamespace(text=text))
                self.assertTrue(matched)


if __name__ == "__main__":
    unittest.main()
