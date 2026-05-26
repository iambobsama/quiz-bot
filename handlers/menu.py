from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database import ensure_user
from keyboards import main_menu_kb, sections_kb, SECTIONS
from states import QuizStates

router = Router()

WELCOME = (
    "👋 Добро пожаловать в тренажёр для подготовки к аттестации\n"
    "<b>профессионального участника рынка ценных бумаг КР</b>!\n\n"
    "📚 <b>Доступные разделы:</b>\n"
    "• Базовая часть\n"
    "• Организация торговли\n"
    "• Брокерская деятельность\n"
    "• Ведение реестра\n"
    "• Депозитарная деятельность\n"
    "• Дилерская деятельность\n"
    "• Доверительное управление\n\n"
    "🎯 <b>Режимы:</b> тренировка, экзамен (с таймером), работа над ошибками\n\n"
    "Выберите действие:"
)

ABOUT = (
    "ℹ️ <b>О боте</b>\n\n"
    "Тренажёр для подготовки к квалификационному экзамену на получение "
    "свидетельства профессионального участника рынка ценных бумаг КР.\n\n"
    "<b>Нормативная база:</b>\n"
    "• Закон КР «О рынке ценных бумаг» №251\n"
    "• Закон КР «Об акционерных обществах» №64\n"
    "• Закон КР «Об инвестиционных фондах» №92\n"
    "• Закон КР «Об ипотечных ценных бумагах» №101\n"
    "• Гражданский кодекс КР (Ч. I и II)\n"
    "• Кодекс о правонарушениях №128\n"
    "• Постановления Правительства КР №519, 536, 344, 647, 265, 275, 251, 252, 417\n\n"
    "Все вопросы основаны на действующем законодательстве КР."
)


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await ensure_user(message.from_user.id, message.from_user.username, message.from_user.first_name)
    await message.answer(WELCOME, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.callback_query(F.data == "main_menu")
async def cb_main_menu(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.edit_text(WELCOME, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.callback_query(F.data == "choose_section")
async def cb_choose_section(cb: CallbackQuery, state: FSMContext):
    await state.set_state(QuizStates.choosing_section)
    await cb.message.edit_text(
        "📚 <b>Выберите раздел для подготовки:</b>",
        reply_markup=sections_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "about")
async def cb_about(cb: CallbackQuery):
    await cb.message.edit_text(ABOUT, reply_markup=main_menu_kb(), parse_mode="HTML")
