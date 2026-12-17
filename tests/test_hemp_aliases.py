import unittest
from types import SimpleNamespace

from handlers.hemp import _is_text_alias, _sell_text_request, hemp_status, router as hemp_router


class HempChatAliasTests(unittest.IsolatedAsyncioTestCase):
    def test_hemp_status_contains_upgrade_and_timers(self):
        status = hemp_status({
            "active_plots": 2,
            "plots": 4,
            "level": 3,
            "xp": 150,
            "leaves": 12,
            "seed_stock": 5,
            "joints": 1,
            "quality": 4,
            "last_collect": None,
            "harvest_at": None,
            "last_joint_smoke": None,
            "last_bong_smoke": None,
        })
        self.assertIn("МОЯ КОНОПЛЯНКА", status)
        self.assertIn("Статус действий", status)
        self.assertIn("150/300 XP", status)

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
