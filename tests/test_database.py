import asyncio
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import database


class DatabaseOptimizationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(self.temp_dir.name) / "test.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_initialization_and_spending(self):
        async def run():
            await database.init_db()
            user = await database.get_or_create_user(101, "tester", "Tester")
            self.assertEqual(user["balance"], database.START_BALANCE)
            self.assertTrue(await database.spend_balance(101, 10))
            changed = await database.get_user(101)
            self.assertEqual(changed["balance"], database.START_BALANCE - 10)
            self.assertFalse(await database.spend_balance(101, changed["balance"] + 1))

        asyncio.run(run())

    def test_duel_result_is_recorded_only_once(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(201, "one", "One")
            await database.get_or_create_user(202, "two", "Two")
            await database.set_account_balance(201, 100)
            await database.set_account_balance(202, 100)
            duel_id = await database.create_duel(1, 201, "One", "dice", 25, 10)
            self.assertTrue(await database.accept_duel(duel_id, 202, "Two"))

            first = await database.record_duel_result(
                duel_id, 201, False, 201, 202, 25
            )
            second = await database.record_duel_result(
                duel_id, 201, False, 201, 202, 25
            )
            self.assertTrue(first)
            self.assertFalse(second)
            winner = await database.get_user(201)
            self.assertEqual(winner["balance"], 125)

        asyncio.run(run())

    def test_roulette_finish_is_recorded_only_once(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(301, "winner", "Winner")
            roulette_id = await database.create_roulette(1, 301, "dice", "100", 1)
            await database.join_roulette(roulette_id, 301, "winner", "Winner")
            await database.start_roulette(roulette_id)

            first = await database.finish_roulette(roulette_id, 301, "Winner")
            second = await database.finish_roulette(roulette_id, 301, "Winner")
            self.assertTrue(first)
            self.assertFalse(second)

        asyncio.run(run())

    def test_hemp_economy_cycle(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(401, "farmer", "Farmer")
            await database.set_account_balance(401, 500)

            collected = await database.collect_hemp(401)
            self.assertTrue(collected[0])
            hemp = await database.get_or_create_hemp(401)
            self.assertGreater(hemp["leaves"], 0)

            planted = await database.plant_hemp(401)
            self.assertTrue(planted[0])
            harvest = await database.harvest_hemp(401)
            self.assertFalse(harvest[0])

            import aiosqlite
            async with aiosqlite.connect(database.DB_PATH) as db:
                await db.execute(
                    "UPDATE user_hemp SET harvest_at = ? WHERE user_id = ?",
                    ("2000-01-01T00:00:00", 401)
                )
                await db.commit()
            harvest = await database.harvest_hemp(401)
            self.assertTrue(harvest[0])
            hemp = await database.get_or_create_hemp(401)
            self.assertGreater(hemp["leaves"], 0)

            async with database.aiosqlite.connect(database.DB_PATH) as db:
                await db.execute("UPDATE user_hemp SET quality = 5 WHERE user_id = ?", (401,))
                await db.commit()
            sold = await database.sell_hemp(401)
            self.assertTrue(sold[0])
            self.assertEqual(sold[2], sold[1])
            after_sale = await database.get_user(401)
            self.assertEqual(after_sale["balance"], 500 + sold[1])

        asyncio.run(run())

    def test_hemp_collect_has_25_minute_cooldown(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(407, "collector", "Collector")

            first = await database.collect_hemp(407)
            self.assertTrue(first[0])
            hemp = await database.get_or_create_hemp(407)
            leaves_after_first = hemp["leaves"]

            blocked = await database.collect_hemp(407)
            self.assertFalse(blocked[0])
            self.assertIn("25 мин.", blocked[2])
            self.assertEqual(blocked[3]["leaves"], leaves_after_first)

            async with database.aiosqlite.connect(database.DB_PATH) as db:
                await db.execute(
                    "UPDATE user_hemp SET last_collect = ? WHERE user_id = ?",
                    ((datetime.now() - timedelta(minutes=25, seconds=1)).isoformat(), 407)
                )
                await db.commit()
            available = await database.collect_hemp(407)
            self.assertTrue(available[0])

        asyncio.run(run())

    def test_hemp_and_casino_cooldowns_scale_with_active_plots(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(409, "farmer", "Farmer")
            await database.get_or_create_hemp(409)
            async with database.aiosqlite.connect(database.DB_PATH) as db:
                await db.execute(
                    "UPDATE user_hemp SET active_plots = 2, last_collect = ? WHERE user_id = ?",
                    (datetime.now().isoformat(), 409)
                )
                await db.commit()

            collected = await database.collect_hemp(409)
            self.assertFalse(collected[0])
            self.assertIn("35 мин.", collected[2])

            allowed, _, reservation = await database.reserve_casino_cooldown(409)
            self.assertTrue(allowed)
            blocked, remaining, _ = await database.reserve_casino_cooldown(409)
            self.assertFalse(blocked)
            self.assertEqual(remaining, 11)

            await database.release_casino_cooldown(409, reservation)
            allowed_again, _, _ = await database.reserve_casino_cooldown(409)
            self.assertTrue(allowed_again)

        asyncio.run(run())

    def test_hemp_sell_supports_partial_amounts(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(408, "seller", "Seller")
            await database.set_account_balance(408, 100)
            hemp = await database.get_or_create_hemp(408)
            async with database.aiosqlite.connect(database.DB_PATH) as db:
                await db.execute("UPDATE user_hemp SET leaves = 10, quality = 5 WHERE user_id = ?", (408,))
                await db.commit()

            partial = await database.sell_hemp(408, 4)
            self.assertEqual(partial[:3], (True, 4, 4))
            self.assertEqual(partial[3]["leaves"], 6)
            user = await database.get_user(408)
            self.assertEqual(user["balance"], 104)

            too_many = await database.sell_hemp(408, 7)
            self.assertFalse(too_many[0])
            self.assertEqual(too_many[3]["leaves"], 6)
            user = await database.get_user(408)
            self.assertEqual(user["balance"], 104)

            remaining = await database.sell_hemp(408)
            self.assertEqual(remaining[:3], (True, 6, 6))
            self.assertEqual(remaining[3]["leaves"], 0)

        asyncio.run(run())

    def test_word_game_scores_each_new_word_once_per_round(self):
        async def run():
            await database.init_db()
            await database.start_word_game(-100, "КОМПЬЮТЕР")

            first = await database.submit_word_game_guess(
                -100, 501, "word_user", "Word User", "КОТ", "КОМПЬЮТЕР"
            )
            duplicate = await database.submit_word_game_guess(
                -100, 502, "another_user", "Another User", "КОТ", "КОМПЬЮТЕР"
            )
            second = await database.submit_word_game_guess(
                -100, 502, "another_user", "Another User", "ПОРТ", "КОМПЬЮТЕР"
            )

            self.assertEqual(first, ("correct", "КОМПЬЮТЕР", 3))
            self.assertEqual(duplicate[0], "duplicate")
            self.assertEqual(second, ("correct", "КОМПЬЮТЕР", 4))

            await database.start_word_game(-100, "КОМПЬЮТЕР")
            next_round = await database.submit_word_game_guess(
                -100, 501, "word_user", "Word User", "КОТ", "КОМПЬЮТЕР"
            )
            self.assertEqual(next_round, ("correct", "КОМПЬЮТЕР", 6))

            await database.start_word_game(-100, "КАЛЕНДАРЬ")
            stale_guess = await database.submit_word_game_guess(
                -100, 501, "word_user", "Word User", "КОТ", "КОМПЬЮТЕР"
            )
            self.assertEqual(stale_guess, ("changed", "КАЛЕНДАРЬ", 0))

        asyncio.run(run())

    def test_hemp_shop_and_seed_pack(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(402, "shopper", "Shopper")
            await database.set_account_balance(402, 1000)

            items = await database.get_shop_items()
            hemp_items = {item["content"]: item for item in items if item["item_type"] == "hemp_item"}
            self.assertIn("seeds", hemp_items)
            self.assertIn("fertilizer", hemp_items)
            self.assertIn("greenhouse", hemp_items)

            success, _, item = await database.buy_item(402, hemp_items["seeds"]["id"])
            self.assertTrue(success)
            hemp = await database.get_or_create_hemp(402)
            self.assertGreaterEqual(hemp["seed_stock"], 15)

            success, _, item = await database.buy_item(402, hemp_items["greenhouse"]["id"])
            self.assertTrue(success)
            hemp = await database.get_or_create_hemp(402)
            self.assertEqual(hemp["plots"], 2)

        asyncio.run(run())

    def test_fertilizer_boosts_harvest_yield_and_is_repriced(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(406, "farmer", "Farmer")
            await database.set_account_balance(406, 1000)

            items = await database.get_shop_items()
            fertilizer = next(item for item in items if item["content"] == "fertilizer")
            self.assertEqual(fertilizer["price"], 5)
            self.assertEqual(fertilizer["description"], "Увеличивает следующий урожай на 20%")
            success, _, _ = await database.buy_item(406, fertilizer["id"])
            self.assertTrue(success)

            async with database.aiosqlite.connect(database.DB_PATH) as db:
                await db.execute(
                    """UPDATE user_hemp
                       SET active_plots = 1, harvest_at = ?, level = 1, quality = 1
                       WHERE user_id = ?""",
                    ("2000-01-01T00:00:00", 406)
                )
                await db.commit()

            harvested = await database.harvest_hemp(406)
            self.assertTrue(harvested[0])
            self.assertEqual(harvested[1], 42)
            hemp = await database.get_or_create_hemp(406)
            self.assertEqual(hemp["quality"], 2)

        asyncio.run(run())

    def test_new_shop_cosmetic_is_purchasable_and_equipped(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(405, "collector", "Collector")
            await database.set_account_balance(405, 1000)

            items = await database.get_shop_items()
            item = next(item for item in items if item["content"] == "🌃 [Ночной Неон]")
            success, _, purchased = await database.buy_item(405, item["id"])

            self.assertTrue(success)
            self.assertEqual(purchased["price"], 320)
            user = await database.get_user(405)
            self.assertEqual(user["balance"], 680)
            self.assertEqual(user["aura"], "🌃 [Ночной Неон]")

        asyncio.run(run())

    def test_craft_and_smoke_economy(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(403, "smoker", "Smoker")
            await database.set_account_balance(403, 500)

            hemp = await database.get_or_create_hemp(403)
            if hemp["leaves"] < 3:
                async with database.aiosqlite.connect(database.DB_PATH) as db:
                    await db.execute("UPDATE user_hemp SET leaves = 3 WHERE user_id = ?", (403,))
                    await db.commit()

            crafted = await database.craft_joint(403)
            self.assertTrue(crafted[0])
            hemp = await database.get_or_create_hemp(403)
            self.assertEqual(hemp["joints"], 1)

            smoked = await database.smoke_joint(403)
            self.assertTrue(smoked[0])
            hemp = await database.get_or_create_hemp(403)
            self.assertEqual(hemp["joints"], 0)
            balance = await database.get_user(403)
            self.assertEqual(balance["balance"], 510)

        asyncio.run(run())

    def test_bong_shop_and_economy(self):
        async def run():
            await database.init_db()
            await database.get_or_create_user(404, "bonguser", "Bong User")
            await database.set_account_balance(404, 500)

            items = await database.get_shop_items()
            bong = next(item for item in items if item["content"] == "bong")
            bought = await database.buy_item(404, bong["id"])
            self.assertTrue(bought[0])

            async with database.aiosqlite.connect(database.DB_PATH) as db:
                await db.execute("UPDATE user_hemp SET leaves = 2 WHERE user_id = ?", (404,))
                await db.commit()

            smoked = await database.smoke_bong(404)
            self.assertTrue(smoked[0])
            hemp = await database.get_or_create_hemp(404)
            self.assertEqual(hemp["leaves"], 0)
            balance = await database.get_user(404)
            self.assertEqual(balance["balance"], 262)

        asyncio.run(run())

    def test_empty_admin_list_denies_everyone(self):
        async def run():
            await database.init_db()
            original_ids = database.ADMIN_IDS
            database.ADMIN_IDS = []
            try:
                self.assertFalse(await database.is_admin(999999))
                self.assertFalse(await database.is_superadmin(999999))
            finally:
                database.ADMIN_IDS = original_ids

        asyncio.run(run())

    def test_explicit_db_admin_is_allowed_but_not_superadmin(self):
        async def run():
            await database.init_db()
            original_ids = database.ADMIN_IDS
            database.ADMIN_IDS = []
            try:
                async with database.aiosqlite.connect(database.DB_PATH) as db:
                    await db.execute(
                        "INSERT OR REPLACE INTO admins "
                        "(user_id, username, is_superadmin) VALUES (?, ?, 0)",
                        (444, "Admin")
                    )
                    await db.commit()
                self.assertTrue(await database.is_admin(444))
                self.assertFalse(await database.is_superadmin(444))
            finally:
                database.ADMIN_IDS = original_ids

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
