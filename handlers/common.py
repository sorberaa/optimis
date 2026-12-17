from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, Command
from database import get_or_create_user
from keyboards.inline import main_menu_keyboard
from config import SHOP_NAME

router = Router()

def help_text() -> str:
    return (
        f"📖 <b>Команды {SHOP_NAME}:</b>\n\n"
        f"• <code>/game</code> или <code>/roulette</code> — рулетка; после заполнения мест стартует админ\n"
        f"• <code>/list_game</code> — запустить игру по готовому списку\n"
        f"• <code>/duel</code> — дуэль 1 на 1\n"
        f"• <code>казино 100</code> или <code>/casino 100</code> — слот на ставку "
        f"(линия: x2, джекпот 777: x10)\n"
        f"• <code>/words</code> или <code>/слова</code> — начать игру в слова в чате\n"
        f"• <code>/hemp</code> — карточка коноплянки\n"
        f"• Действия в чате: <b>сбор</b>, <b>посадить</b>, <b>урожай</b>, <b>продать</b>, "
        f"<b>скрутить</b>, <b>хапнуть</b>, <b>хапнуть с бонга</b>\n"
        f"• Slash-действия: <code>/collect</code>, <code>/plant</code>, <code>/harvest</code>, "
        f"<code>/sell</code>, <code>/craft</code>, <code>/smoke</code>, <code>/bong</code>\n"
        f"• Топы: <code>/top_cannabis</code>, <code>/top_bush</code>, <code>/top_money</code>\n"
        f"• <code>/shop</code> — магазин цифровых приколов\n"
        f"• <code>/profile</code> — профиль; <code>/balance</code> — быстрый баланс\n"
        f"• <code>/menu</code> или <code>/premium</code> — главное меню и клуб фермеров\n"
        f"• <code>/bonus</code> — забрать бонус дня\n"
        f"• <code>/top</code> — топ игроков"
        f"\n\n💡 Для текстовых команд в группе отключите Group Privacy у бота "
        f"в @BotFather (<code>/setprivacy</code> → Disable)."
    )

@router.message(CommandStart())
async def cmd_start(message: Message):
    user = await get_or_create_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name
    )

    text = (
        f"🔥 <b>Клуб {SHOP_NAME}</b>\n\n"
        f"👤 {message.from_user.mention_html()} | 💰 Баланс: <code>{user['balance']}</code> 🪙\n\n"
        f"Игровой аккаунт автоматически привязан к Telegram ID <code>{message.from_user.id}</code>.\n"
        f"Чат-игры, цифровой магазин и собственная коноплянка!\n"
        f"Выбирай действие ниже 👇"
    )
    await message.answer(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")


@router.message(Command("menu"))
async def cmd_menu(message: Message):
    await cmd_start(message)

@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(help_text(), parse_mode="HTML")

@router.callback_query(F.data == "help")
async def cb_help(callback: CallbackQuery):
    await callback.message.edit_text(
        help_text(),
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(F.data == "back_main")
async def cb_back_main(callback: CallbackQuery):
    user = await get_or_create_user(
        user_id=callback.from_user.id,
        username=callback.from_user.username,
        full_name=callback.from_user.full_name
    )

    text = (
        f"🔥 <b>Клуб {SHOP_NAME}</b>\n\n"
        f"👤 {callback.from_user.mention_html()} | 💰 Баланс: <code>{user['balance']}</code> 🪙"
    )
    await callback.message.edit_text(text, reply_markup=main_menu_keyboard(), parse_mode="HTML")
    await callback.answer()
