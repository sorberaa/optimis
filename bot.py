import asyncio
import logging
import os
import sys
import time
from aiohttp import web
from aiogram import BaseMiddleware, Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.types import (
    BotCommand,
    BotCommandScopeAllGroupChats,
    CallbackQuery,
    Message,
)

from config import BOT_TOKEN, SHOP_NAME
from database import init_db, is_account_banned
from handlers import main_router

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("OptimusGangBot")

async def health_check(request):
    return web.Response(text="Optimus Gang Bot is alive and running!")

async def start_health_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info("Веб-сервер проверки состояния запущен на порту %s", port)
    return runner

class AccountBanMiddleware(BaseMiddleware):
    _cache = {}
    _cache_ttl = 30

    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)
        if not user:
            return await handler(event, data)

        now = time.monotonic()
        cached = self._cache.get(user.id)
        if cached is None or cached[0] + self._cache_ttl < now:
            banned = await is_account_banned(user.id)
            self._cache[user.id] = (now, banned)
        else:
            banned = cached[1]

        if banned:
            if isinstance(event, Message):
                await event.answer("⛔ Ваш игровой аккаунт заблокирован.")
            elif isinstance(event, CallbackQuery):
                await event.answer("⛔ Ваш игровой аккаунт заблокирован.", show_alert=True)
            return None
        return await handler(event, data)

async def set_bot_commands(bot: Bot):
    """Установка подсказок команд в меню Telegram."""
    commands = [
        BotCommand(command="start", description="🏠 Главное меню"),
        BotCommand(command="duel", description="⚔️ Создать дуэль на ставку"),
        BotCommand(command="roulette", description="🎰 Создать рулетку"),
        BotCommand(command="list_game", description="📋 Запустить игру по списку"),
        BotCommand(command="profile", description="👤 Мой профиль и баланс"),
        BotCommand(command="casino", description="🎰 Играть в казино на ставку"),
        BotCommand(command="shop", description="🛍 Магазин Optimus Gang"),
        BotCommand(command="hemp", description="🌿 Коноплянка"),
        BotCommand(command="collect", description="🌿 Собрать коноплю"),
        BotCommand(command="plant", description="🌱 Посадить семя"),
        BotCommand(command="harvest", description="🧺 Собрать урожай"),
        BotCommand(command="sell", description="💵 Продать листья"),
        BotCommand(command="balance", description="💰 Мой баланс"),
        BotCommand(command="top_cannabis", description="🌿 Топ по конопле"),
        BotCommand(command="top_bush", description="🪴 Топ по кустам"),
        BotCommand(command="top_money", description="💰 Топ по монетам"),
        BotCommand(command="words", description="🔤 Игра в слова"),
        BotCommand(command="bonus", description="🎁 Забрать ежедневный бонус"),
        BotCommand(command="top", description="🏆 Зал славы игроков"),
        BotCommand(command="admin", description="👑 Панель управления"),
        BotCommand(command="help", description="📖 Правила и справка")
    ]
    await bot.set_my_commands(commands)
    await bot.set_my_commands(commands, scope=BotCommandScopeAllGroupChats())

async def main():
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN не указан в переменных окружения! Пожалуйста, добавьте токен бота.")
        return

    logger.info(f"🚀 Запуск бота для клуба и магазина «{SHOP_NAME}»...")

    # Инициализация базы данных SQLite
    await init_db()
    logger.info("📦 База данных SQLite успешно инициализирована.")
    health_server = await start_health_server()

    # Создание экземпляра бота
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )

    dp = Dispatcher()
    account_ban_middleware = AccountBanMiddleware()
    dp.message.outer_middleware(account_ban_middleware)
    dp.callback_query.outer_middleware(account_ban_middleware)
    dp.include_router(main_router)

    # Установка меню команд
    try:
        await set_bot_commands(bot)
    except Exception as e:
        logger.warning(f"Не удалось установить команды бота: {e}")

    # Удаление вебхука перед запуском поллинга
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("✅ Бот успешно подключен к Telegram API и готов к игре!")

    try:
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )
    finally:
        await bot.session.close()
        await health_server.cleanup()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
