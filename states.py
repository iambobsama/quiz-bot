from aiogram.fsm.state import State, StatesGroup


class QuizStates(StatesGroup):
    choosing_section = State()
    choosing_mode    = State()
    in_quiz          = State()
