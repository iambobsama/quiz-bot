from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
 
SECTIONS = {
    "base":       "📌 Базовая часть",
    "trading":    "📈 Организация торговли",
    "broker":     "🤝 Брокерская деятельность",
    "registry":   "📋 Ведение реестра",
    "depository": "🏦 Депозитарная деятельность",
    "dealer":     "💼 Дилерская деятельность",
    "trust":      "🔄 Доверительное управление",
}
 
MODES = {
    "train":    "🎓 Тренировка (все вопросы)",
    "exam":     "⏱ Экзамен (40 вопросов, 45 мин)",
    "tickets":  "🎫 Билеты (по 20 вопросов)",
    "mistakes": "❌ Работа над ошибками",
}
 
OPTION_LABELS = ["А", "Б", "В", "Г"]
TICKET_SIZE = 20
PASS_PCT = 75
 
 
def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📚 Выбрать раздел", callback_data="choose_section")],
        [InlineKeyboardButton(text="📊 Статистика",     callback_data="stats")],
        [InlineKeyboardButton(text="ℹ️ О боте",          callback_data="about")],
    ])
 
 
def sections_kb() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"section:{key}")]
        for key, label in SECTIONS.items()
    ]
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
 
 
def modes_kb(section: str) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"mode:{section}:{key}")]
        for key, label in MODES.items()
    ]
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="choose_section")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
 
 
def tickets_kb(section: str, total_questions: int, ticket_stats: dict) -> InlineKeyboardMarkup:
    """Экран выбора билета с прогрессом."""
    import math
    total_tickets = math.ceil(total_questions / TICKET_SIZE)
    buttons = []
    row = []
    for t in range(1, total_tickets + 1):
        stat = ticket_stats.get(t)
        if stat is None:
            label = f"📄 Билет {t}"
        elif stat["passed"]:
            label = f"✅ Билет {t} ({stat['best_pct']}%)"
        else:
            label = f"❌ Билет {t} ({stat['best_pct']}%)"
        row.append(InlineKeyboardButton(text=label, callback_data=f"ticket:{section}:{t}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data=f"section:{section}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
 
 
def answer_kb(options: list[str], question_idx: int) -> InlineKeyboardMarkup:
    # Варианты ответов отображаются в тексте сообщения — кнопки только с буквами
    buttons = [[
        InlineKeyboardButton(
            text=OPTION_LABELS[i],
            callback_data=f"answer:{question_idx}:{i}"
        )
        for i in range(len(options))
    ]]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
 
 
def next_question_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➡️ Следующий вопрос", callback_data="next_question")],
        [InlineKeyboardButton(text="🏠 Главное меню",     callback_data="main_menu")],
    ])
 
 
def finish_kb(show_repeat: bool = True) -> InlineKeyboardMarkup:
    rows = []
    if show_repeat:
        rows.append([InlineKeyboardButton(text="🔄 Ещё раз",         callback_data="repeat_section")])
    rows.append([InlineKeyboardButton(text="📚 Другой раздел",       callback_data="choose_section")])
    rows.append([InlineKeyboardButton(text="🏠 Главное меню",        callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
 
 
def ticket_finish_kb(section: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Повторить билет",   callback_data="repeat_section")],
        [InlineKeyboardButton(text="🎫 Все билеты",        callback_data=f"mode:{section}:tickets")],
        [InlineKeyboardButton(text="📚 Другой раздел",     callback_data="choose_section")],
        [InlineKeyboardButton(text="🏠 Главное меню",      callback_data="main_menu")],
    ])
 
 
def stats_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="main_menu")],
    ])