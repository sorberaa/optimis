import random
from collections import Counter

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from database import (
    get_word_game_target,
    start_word_game,
    submit_word_game_guess,
)

router = Router()

WORD_GAME_TARGETS = (
    "КОМПЬЮТЕР",
    "КАЛЕНДАРЬ",
    "ПОДСНЕЖНИК",
    "ЭЛЕКТРИЧКА",
    "КАРАНДАШ",
    "ПРАЗДНИК",
    "АКВАРИУМ",
    "МОЛОКОЗАВОД",
    "РАДИОСТАНЦИЯ",
    "ПРИКЛЮЧЕНИЕ",
    "КОНСТРУКТОР",
)

WORD_GAME_WORDS = set("""
АРКА АРЕНА БАК БАЛ БАНК БАР БАРС БЕЛКА БИЛЕТ БИТ БЛИК БОК БОР БОРТ
БРАК БРАТ БЫК ВАЗА ВАЛ ВАР ВЕТЕР ВИД ВИНО ВИЗА ВОЛК ВОЛНА ВОЗ ВОЗА
ВОДА ВОКАЛ ВОН ВОР ВРАГ ГОД ГОЛ ГОРА ГОРЕ ГОРОД ГРОМ ДАР ДАТА ДВОР
ДЕЛО ДЕНЬ ДОМ ДОК ДОЛГ ЖАР ЗАД ЗАЛ ЗАРЯ ЗАТОР ЗВОН ЗИМА ЗНАК ЗОВ
ЗОВИ ЗОНА ИВА ИГРА ИСК КАДР КАРА КАРТА КЕДР КИТ КЛАД КЛИН КЛИП КЛЮЧ
КОД КОЗА КОМ КОМАР КОН КОТ КРАН КРИК КРОТ КРУГ КУБ КУЗОВ ЛАД ЛАК
ЛЕС ЛЕТ ЛЕТО ЛИК ЛИСТ ЛОБ ЛОМ ЛУК ЛУНА МАК МАРКА МАРС МАТЬ МЕЛ МЕТР
МИР МОРЕ МОСТ МУКА МЯСО НОГА НОС НОТА НИВА НИЗ ОКО ОСА ОТЕЦ ПАРК
ПАР ПАЗ ПЕНЬ ПИК ПИР ПЛАН ПЛОД ПОЛЕ ПОЛК ПОРТ ПОТ ПОТОК ПОЧТА РАК
РАМА РАНА РЕКА РЕПА РИС РОК РОМ РОТ РУКА РУЛЬ РЫБА САД САНИ СВЕТ
СЕНО СЕТЬ СОН СОК СОЛЬ СОРТ СПОРТ СТАН СТАРТ СТОЛ СТУЛ СТОН СУД
СУК СУП ТАРА ТЕМП ТЕНЬ ТИР ТОК ТОМ ТОН ТОРТ ТОП ТРИ ТРОП ТРУД УГОЛ
УЖИН УКОЛ УТКА ФЕН ФОРТ ХОД ЧАЙ ЧЕК ЧЕЛКА ЧЕСТЬ ЧИСЛО ШАР ШКОЛА ШОВ
ШУМ ЭТАЖ НАВОЗ НИЗ ЗОВ
""".split())


def available_words(target: str) -> set[str]:
    target_letters = Counter(target.upper())
    return {
        word for word in WORD_GAME_WORDS
        if len(word) >= 3
        and word != target.upper()
        and all(count <= target_letters[letter] for letter, count in Counter(word).items())
    }


def is_valid_word(word: str, target: str) -> bool:
    normalized = word.strip().upper()
    return normalized in available_words(target)


def choose_target(previous_target: str | None = None) -> str:
    candidates = [
        target for target in WORD_GAME_TARGETS
        if len(available_words(target)) >= 5
    ]
    if previous_target and len(candidates) > 1:
        candidates = [target for target in candidates if target != previous_target]
    return random.choice(candidates)


@router.message(Command("words", "слова"))
async def cmd_start_word_game(message: Message):
    previous_target = await get_word_game_target(message.chat.id)
    target = choose_target(previous_target)
    await start_word_game(message.chat.id, target)
    await message.answer(
        "🔤 <b>Игра в слова началась!</b>\n"
        "Составляйте слова из букв:\n"
        f"<b>{target}</b>\n"
        "Принимаются слова от 3 букв. За каждое новое слово начисляется "
        "столько очков, сколько в нём букв."
    )


@router.message(
    lambda message: message.text is not None
    and message.text.strip().upper() in WORD_GAME_WORDS
)
async def handle_word_guess(message: Message):
    word = (message.text or "").strip().upper()
    target = await get_word_game_target(message.chat.id)
    if not target or not is_valid_word(word, target):
        return

    status, current_target, total_score = await submit_word_game_guess(
        message.chat.id,
        message.from_user.id,
        message.from_user.username,
        message.from_user.full_name,
        word,
        target,
    )
    if status != "correct":
        return

    await message.answer(
        f"{message.from_user.mention_html()}, правильно! Начислено {len(word)} очков.\n"
        f"Попробуй найти ещё: <b>{current_target}</b>\n"
        f"Твой счёт в этом чате: <b>{total_score}</b>"
    )
