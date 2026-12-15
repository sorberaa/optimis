import html
import re
import unicodedata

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
)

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
    return (
        f"🌿 У тебя: <b>{hemp['leaves']}</b>\n"
        f"🌱 Семян: <b>{hemp['seed_stock']}</b>\n"
        f"🚬 Косяков: <b>{hemp['joints']}</b>\n"
        f"🧪 Качество урожая: <b>{hemp['quality']}/5</b>\n"
        f"Грядки: <b>{active}/{plots}</b>\n\n"
        "Пиши в чат: <b>сбор</b>, <b>посадить</b>, <b>урожай</b>, "
        "<b>продать [количество]</b>, <b>скрутить</b>, <b>хапнуть</b> "
        "или <b>хапнуть с бонга</b>.\n"
        "Продажа: <b>1 🌿 = 1 🪙</b>; без количества продаётся весь запас."
    )


async def show_hemp(message: Message, user_id: int, username: str | None, full_name: str):
    await get_or_create_user(user_id, username, full_name)
    hemp = await get_or_create_hemp(user_id)
    await message.answer(
        hemp_status(hemp),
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
    await show_hemp(
        callback.message,
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.full_name
    )
    await callback.answer()


@router.callback_query(F.data == "hemp:collect")
async def cb_hemp_collect(callback: CallbackQuery):
    success, amount, notice, hemp = await collect_hemp(callback.from_user.id)
    text = (
        f"🌿 Собрал коноплю\n+{amount} 🌿\nУ тебя: <b>{hemp['leaves']}</b>"
        if success else f"⏳ <b>{html.escape(notice)}</b>"
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer("Собрали!" if success else "Подожди немного.", show_alert=not success)


@router.callback_query(F.data == "hemp:plant")
async def cb_hemp_plant(callback: CallbackQuery):
    success, notice, hemp = await plant_hemp(callback.from_user.id)
    text = (
        "🌱 Посадил коноплю" if success else f"⏳ <b>{html.escape(notice)}</b>"
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer("Посажено!" if success else "Сделать не получилось.", show_alert=not success)


@router.callback_query(F.data == "hemp:harvest")
async def cb_hemp_harvest(callback: CallbackQuery):
    success, amount, notice, hemp = await harvest_hemp(callback.from_user.id)
    text = (
        f"🧺 Собрал урожай\n+{amount} 🌿\nУ тебя: <b>{hemp['leaves']}</b>"
        if success else f"⏳ <b>{html.escape(notice)}</b>"
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer("Урожай собран!" if success else "Пока рано.", show_alert=not success)


@router.callback_query(F.data == "hemp:sell")
async def cb_hemp_sell(callback: CallbackQuery):
    success, leaves, coins, hemp = await sell_hemp(callback.from_user.id)
    if success:
        text = f"💵 Продал {leaves} 🌿 за {coins} 🪙"
    else:
        text = "🌿 В амбаре пока нет листьев."
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer("Продано!" if success else "Нечего продавать.", show_alert=not success)


@router.callback_query(F.data == "hemp:craft")
async def cb_hemp_craft(callback: CallbackQuery):
    success, notice, hemp = await craft_joint(callback.from_user.id)
    text = f"🚬 {notice}" if success else f"🌿 {notice}"
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer("Косяк готов!" if success else "Не получилось.", show_alert=not success)


@router.callback_query(F.data == "hemp:smoke")
async def cb_hemp_smoke(callback: CallbackQuery):
    success, notice, hemp = await smoke_joint(callback.from_user.id)
    text = f"💨 {notice}" if success else f"⏳ {notice}"
    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer("Дунул!" if success else "Нельзя дунуть.", show_alert=not success)


@router.callback_query(F.data == "hemp:bong")
async def cb_hemp_bong(callback: CallbackQuery):
    success, notice, hemp = await smoke_bong(callback.from_user.id)
    text = f"💧 {notice}" if success else f"🌿 {notice}"
    await callback.message.edit_text(text, parse_mode="HTML")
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
        parse_mode="HTML"
    )
    await callback.answer()
