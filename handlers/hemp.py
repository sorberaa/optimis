import html
import re
import unicodedata
from datetime import datetime, timedelta

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from database import (
    collect_hemp,
    craft_joint,
    get_or_create_hemp,
    get_or_create_user,
    harvest_hemp,
    plant_hemp,
    sell_hemp,
    smoke_bong,
    smoke_joint,
    get_top_hemp,
    get_top_players,
    get_user,
)
from keyboards.inline import hemp_keyboard

router = Router()

SELL_ALL_ALIASES = {"продать", "продать все", "продать всё"}


def _is_text_alias(*aliases: str):
    normalized_aliases = {alias.casefold() for alias in aliases}

    def matches(message: Message) -> bool:
        text = unicodedata.normalize("NFKC", message.text or "").casefold().strip()
        text = text.strip(".,!?;:…-—–'\"«»()[]{}")
        text = " ".join(text.split())
        return text in normalized_aliases

    return matches


def _sell_text_request(message: Message) -> tuple[bool, int | None]:
    text = unicodedata.normalize("NFKC", message.text or "").casefold().strip()
    text = " ".join(text.split())
    if text in SELL_ALL_ALIASES:
        return True, None

    match = re.fullmatch(r"продать\s+(-?\d+)", text)
    if not match:
        return False, None
    amount_text = match.group(1)
    if len(amount_text.lstrip("-")) > 10:
        return True, -1
    return True, int(amount_text)


def hemp_status(hemp: dict) -> str:
    active = hemp["active_plots"]
    plots = hemp["plots"]
    level = hemp["level"]
    xp = hemp["xp"]
    xp_needed = level * 100
    progress = min(10, int(xp / xp_needed * 10)) if xp_needed else 10
    xp_bar = "▓" * progress + "░" * (10 - progress)

    def remaining(value: str | None, cooldown_minutes: int) -> str:
        if not value:
            return "готово"
        try:
            finish = datetime.fromisoformat(value) + timedelta(minutes=cooldown_minutes)
            left = finish - datetime.now()
        except Exception:
            return "готово"
        if left.total_seconds() <= 0:
            return "готово"
        minutes = max(1, int((left.total_seconds() + 59) // 60))
        if minutes >= 60:
            hours, rest = divmod(minutes, 60)
            return f"{hours} ч. {rest} мин."
        return f"{minutes} мин."

    collect_left = remaining(hemp["last_collect"], 25 + 5 * active)
    harvest_left = "готово"
    if hemp["harvest_at"]:
        try:
            left = datetime.fromisoformat(hemp["harvest_at"]) - datetime.now()
            if left.total_seconds() > 0:
                minutes = max(1, int((left.total_seconds() + 59) // 60))
                harvest_left = f"{minutes} мин."
        except Exception:
            harvest_left = "готово"

    joint_left = remaining(hemp["last_joint_smoke"], 5)
    bong_left = remaining(hemp["last_bong_smoke"], 5)

    return (
        "🌿 <b>МОЯ КОНОПЛЯНКА</b>\n"
        "━━━━━━━━━━━━━━\n"
        f"🏅 Уровень: <b>{level}</b>\n"
        f"{xp_bar} <b>{xp}/{xp_needed} XP</b>\n\n"
        f"🌿 Листья: <b>{hemp['leaves']}</b>\n"
        f"🌱 Семена: <b>{hemp['seed_stock']}</b>\n"
        f"🚬 Косяки: <b>{hemp['joints']}</b>\n"
        f"🧪 Качество: <b>{hemp['quality']}/5</b>\n"
        f"🪴 Грядки: <b>{active}/{plots}</b>\n\n"
        "<b>Статус действий</b>\n"
        f"🌿 Сбор: <b>{collect_left}</b>\n"
        f"🧺 Урожай: <b>{harvest_left}</b>\n"
        f"💨 Косяк: <b>{joint_left}</b>\n"
        f"💧 Бонг: <b>{bong_left}</b>\n\n"
        "Продажа: <b>1 🌿 = 1 🪙</b>\n"
        "Выбирай действие кнопками ниже."
    )


async def show_hemp(message: Message, user_id: int, username: str | None, full_name: str):
    await get_or_create_user(user_id, username, full_name)
    hemp = await get_or_create_hemp(user_id)
    await message.answer(
        hemp_status(hemp),
        reply_markup=hemp_keyboard(),
        parse_mode="HTML"
    )


@router.message(Command("hemp"))
async def cmd_hemp(message: Message):
    await show_hemp(
        message,
        message.from_user.id,
        message.from_user.username,
        message.from_user.full_name
    )


@router.message(Command("collect", "сбор"))
async def cmd_collect_command(message: Message):
    await cmd_collect_hemp(message)


@router.message(Command("plant", "посадить"))
async def cmd_plant_command(message: Message):
    await cmd_plant_hemp(message)


@router.message(Command("harvest", "урожай"))
async def cmd_harvest_command(message: Message):
    await cmd_harvest_hemp(message)


@router.message(Command("sell", "продать"))
async def cmd_sell_command(message: Message):
    parts = (message.text or "").split(maxsplit=1)
    amount = None
    if len(parts) == 2:
        try:
            amount = int(parts[1])
        except ValueError:
            await message.answer("Используй формат: <code>/sell 5</code> или <code>/sell</code>.", parse_mode="HTML")
            return
    await cmd_sell_hemp(message, amount)


@router.message(Command("craft", "скрутить_косяк"))
async def cmd_craft_command(message: Message):
    await cmd_craft_joint(message)


@router.message(Command("smoke", "дунуть"))
async def cmd_smoke_command(message: Message):
    await cmd_smoke_joint(message)


@router.message(Command("bong", "покурить_из_бонга"))
async def cmd_bong_command(message: Message):
    await cmd_smoke_bong(message)


def _top_name(row: dict) -> str:
    name = row.get("nickname") or row.get("username") or row.get("full_name") or str(row["user_id"])
    return html.escape(str(name))


@router.message(Command("top_cannabis", "topbush"))
async def cmd_top_cannabis(message: Message):
    rows = await get_top_hemp(limit=10, by="leaves")
    medals = ["🥇", "🥈", "🥉", "4.", "5.", "6.", "7.", "8.", "9.", "10."]
    lines = [
        f"{medals[i]} <b>{_top_name(row)}</b> — <b>{row['leaves']}</b> 🌿"
        for i, row in enumerate(rows)
    ]
    await message.answer(
        "🌿 <b>ТОП ПО КОНОПЛЕ</b>\n\n" + ("\n".join(lines) if lines else "Пока нет фермеров."),
        parse_mode="HTML"
    )


@router.message(Command("top_bush"))
async def cmd_top_bush(message: Message):
    rows = await get_top_hemp(limit=10, by="bush")
    medals = ["🥇", "🥈", "🥉", "4.", "5.", "6.", "7.", "8.", "9.", "10."]
    lines = [
        f"{medals[i]} <b>{_top_name(row)}</b> — грядки: {row['plots']}, ур. {row['level']}"
        for i, row in enumerate(rows)
    ]
    await message.answer(
        "🪴 <b>ТОП ПО КУСТАМ</b>\n\n" + ("\n".join(lines) if lines else "Пока нет фермеров."),
        parse_mode="HTML"
    )


@router.message(Command("top_money"))
async def cmd_top_money(message: Message):
    rows = await get_top_players(limit=10, by="balance")
    medals = ["🥇", "🥈", "🥉", "4.", "5.", "6.", "7.", "8.", "9.", "10."]
    lines = [
        f"{medals[i]} <b>{html.escape(str(row['display_name']))}</b> — <b>{row['balance']}</b> 🪙"
        for i, row in enumerate(rows)
    ]
    await message.answer(
        "💰 <b>ТОП ПО МОНЕТАМ</b>\n\n" + ("\n".join(lines) if lines else "Пока нет игроков."),
        parse_mode="HTML"
    )


@router.message(Command("premium"))
async def cmd_premium(message: Message):
    await message.answer(
        "👑 <b>FERMA CLUB</b>\n\n"
        "Статус для активных фермеров с увеличенным комфортом:\n"
        "• красивые титулы и ауры;\n"
        "• приоритетные места в новых сезонных рейтингах;\n"
        "• особые события и награды за серии действий.\n\n"
        "Статус пока формируется по активности в боте.",
        parse_mode="HTML"
    )


async def cmd_collect_hemp(message: Message):
    await get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    success, amount, notice, hemp = await collect_hemp(message.from_user.id)
    if success:
        await message.answer(
            f"🌿 Собрал коноплю\n+{amount} 🌿\nУ тебя: <b>{hemp['leaves']}</b>",
            parse_mode="HTML"
        )
    else:
        await message.answer(f"⏳ {html.escape(notice)}", parse_mode="HTML")


async def cmd_plant_hemp(message: Message):
    await get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    success, notice, hemp = await plant_hemp(message.from_user.id)
    await message.answer(
        "🌱 Посадил коноплю" if success else f"⏳ {html.escape(notice)}",
        parse_mode="HTML"
    )


async def cmd_sell_hemp(message: Message, amount: int | None = None):
    await get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    if amount is not None and not 1 <= amount <= 2_147_483_647:
        await message.answer("Укажи положительное количество листьев для продажи.")
        return

    success, leaves, coins, hemp = await sell_hemp(message.from_user.id, amount)
    if success:
        await message.answer(
            f"🥷🏿 Продажа конопли\n"
            f"Курс: 1 🌿 = 1 🪙\n"
            f"Продано: {leaves} 🌿 за {coins} 🪙\n"
            f"Осталось: {hemp['leaves']} 🌿",
            parse_mode="HTML"
        )
    elif amount is not None and hemp.get("leaves", 0) < amount:
        await message.answer(
            f"🌿 У тебя только {hemp.get('leaves', 0)} листьев, продать {amount} не получится."
        )
    else:
        await message.answer("🌿 В амбаре пока нет листьев для продажи.", parse_mode="HTML")


async def cmd_craft_joint(message: Message):
    await get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    success, notice, hemp = await craft_joint(message.from_user.id)
    if success:
        await message.answer(
            f"🚬 <b>{html.escape(notice)}</b>\nУ тебя косяков: <b>{hemp['joints']}</b>",
            parse_mode="HTML"
        )
    else:
        await message.answer(f"🌿 {html.escape(notice)}", parse_mode="HTML")


async def cmd_smoke_joint(message: Message):
    await get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    success, notice, hemp = await smoke_joint(message.from_user.id)
    await message.answer(
        f"💨 {html.escape(notice)}" if success else f"⏳ {html.escape(notice)}",
        parse_mode="HTML"
    )


async def cmd_smoke_bong(message: Message):
    await get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    success, notice, hemp = await smoke_bong(message.from_user.id)
    await message.answer(
        f"💧 {html.escape(notice)}" if success else f"🌿 {html.escape(notice)}",
        parse_mode="HTML"
    )


@router.message(_is_text_alias("сбор", "собрать", "собрать коноплю"))
async def text_collect_hemp(message: Message):
    await cmd_collect_hemp(message)


@router.message(_is_text_alias("посадить", "посадить семя"))
async def text_plant_hemp(message: Message):
    await cmd_plant_hemp(message)


@router.message(_is_text_alias("урожай", "собрать урожай"))
async def text_harvest_hemp(message: Message):
    await cmd_harvest_hemp(message)


@router.message(lambda message: _sell_text_request(message)[0])
async def text_sell_hemp(message: Message):
    _, amount = _sell_text_request(message)
    await cmd_sell_hemp(message, amount)


@router.message(_is_text_alias("скрутить", "скрутить косяк"))
async def text_craft_joint(message: Message):
    await cmd_craft_joint(message)


@router.message(_is_text_alias("хапнуть", "дунуть"))
async def text_smoke_joint(message: Message):
    await cmd_smoke_joint(message)


@router.message(_is_text_alias("хапнуть с бонга", "покурить с бонга", "бонг"))
async def text_smoke_bong(message: Message):
    await cmd_smoke_bong(message)


async def cmd_harvest_hemp(message: Message):
    await get_or_create_user(message.from_user.id, message.from_user.username, message.from_user.full_name)
    success, amount, notice, hemp = await harvest_hemp(message.from_user.id)
    if success:
        await message.answer(
            f"🧺 Собрал урожай\n+{amount} 🌿\nУ тебя: <b>{hemp['leaves']}</b>",
            parse_mode="HTML"
        )
    else:
        await message.answer(f"⏳ <b>{html.escape(notice)}</b>", parse_mode="HTML")


@router.callback_query(F.data == "hemp")
async def cb_hemp(callback: CallbackQuery):
    await get_or_create_user(callback.from_user.id, callback.from_user.username, callback.from_user.full_name)
    hemp = await get_or_create_hemp(callback.from_user.id)
    await callback.message.edit_text(
        hemp_status(hemp),
        reply_markup=hemp_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


async def refresh_hemp_callback(callback: CallbackQuery, text: str) -> None:
    hemp = await get_or_create_hemp(callback.from_user.id)
    await callback.message.edit_text(
        f"{text}\n\n{hemp_status(hemp)}",
        reply_markup=hemp_keyboard(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "hemp:collect")
async def cb_hemp_collect(callback: CallbackQuery):
    success, amount, notice, hemp = await collect_hemp(callback.from_user.id)
    text = (
        f"🌿 Собрал коноплю\n+{amount} 🌿\nУ тебя: <b>{hemp['leaves']}</b>"
        if success else f"⏳ <b>{html.escape(notice)}</b>"
    )
    await refresh_hemp_callback(callback, text)
    await callback.answer("Собрали!" if success else "Подожди немного.", show_alert=not success)


@router.callback_query(F.data == "hemp:plant")
async def cb_hemp_plant(callback: CallbackQuery):
    success, notice, hemp = await plant_hemp(callback.from_user.id)
    text = (
        "🌱 Посадил коноплю" if success else f"⏳ <b>{html.escape(notice)}</b>"
    )
    await refresh_hemp_callback(callback, text)
    await callback.answer("Посажено!" if success else "Сделать не получилось.", show_alert=not success)


@router.callback_query(F.data == "hemp:harvest")
async def cb_hemp_harvest(callback: CallbackQuery):
    success, amount, notice, hemp = await harvest_hemp(callback.from_user.id)
    text = (
        f"🧺 Собрал урожай\n+{amount} 🌿\nУ тебя: <b>{hemp['leaves']}</b>"
        if success else f"⏳ <b>{html.escape(notice)}</b>"
    )
    await refresh_hemp_callback(callback, text)
    await callback.answer("Урожай собран!" if success else "Пока рано.", show_alert=not success)


@router.callback_query(F.data == "hemp:sell")
async def cb_hemp_sell(callback: CallbackQuery):
    success, leaves, coins, hemp = await sell_hemp(callback.from_user.id)
    if success:
        text = f"💵 Продал {leaves} 🌿 за {coins} 🪙"
    else:
        text = "🌿 В амбаре пока нет листьев."
    await refresh_hemp_callback(callback, text)
    await callback.answer("Продано!" if success else "Нечего продавать.", show_alert=not success)


@router.callback_query(F.data == "hemp:craft")
async def cb_hemp_craft(callback: CallbackQuery):
    success, notice, hemp = await craft_joint(callback.from_user.id)
    text = f"🚬 {notice}" if success else f"🌿 {notice}"
    await refresh_hemp_callback(callback, text)
    await callback.answer("Косяк готов!" if success else "Не получилось.", show_alert=not success)


@router.callback_query(F.data == "hemp:smoke")
async def cb_hemp_smoke(callback: CallbackQuery):
    success, notice, hemp = await smoke_joint(callback.from_user.id)
    text = f"💨 {notice}" if success else f"⏳ {notice}"
    await refresh_hemp_callback(callback, text)
    await callback.answer("Дунул!" if success else "Нельзя дунуть.", show_alert=not success)


@router.callback_query(F.data == "hemp:bong")
async def cb_hemp_bong(callback: CallbackQuery):
    success, notice, hemp = await smoke_bong(callback.from_user.id)
    text = f"💧 {notice}" if success else f"🌿 {notice}"
    await refresh_hemp_callback(callback, text)
    await callback.answer("Дунул из бонга!" if success else "Нет бонга.", show_alert=not success)


@router.callback_query(F.data == "hemp:top")
async def cb_hemp_top(callback: CallbackQuery):
    rows = await get_top_hemp()
    lines = []
    medals = ["🥇", "🥈", "🥉"]
    for i, row in enumerate(rows, 1):
        name = row["nickname"] or row["username"] or row["full_name"] or str(row["user_id"])
        lines.append(
            f"{medals[i-1] if i <= 3 else f'{i}.'} <b>{html.escape(str(name))}</b> "
            f"— ур. {row['level']}, {row['leaves']} 🌿"
        )
    await callback.message.edit_text(
        "🏆 <b>ТОП ФЕРМЕРОВ</b>\n\n" + ("\n".join(lines) if lines else "Пока нет фермеров."),
        reply_markup=hemp_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()
