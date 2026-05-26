import math
import time
from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext
 
from database import save_answer, save_exam_session, save_ticket_result, get_wrong_question_ids, get_ticket_stats
from keyboards import (
    modes_kb, answer_kb, next_question_kb, finish_kb,
    ticket_finish_kb, tickets_kb, SECTIONS, OPTION_LABELS, TICKET_SIZE, PASS_PCT
)
from questions_loader import get_questions, get_ticket_questions, count_tickets, load_section
from states import QuizStates
 
router = Router()
EXAM_DURATION = 45 * 60
 
 
# ─── Выбор раздела ────────────────────────────────────────────────────────────
 
@router.callback_query(F.data.startswith("section:"))
async def cb_select_section(cb: CallbackQuery, state: FSMContext):
    section = cb.data.split(":")[1]
    await state.update_data(section=section)
    await state.set_state(QuizStates.choosing_mode)
    section_name = SECTIONS.get(section, section)
    total_q = len(load_section(section))
    total_t = count_tickets(section)
    await cb.message.edit_text(
        f"📂 <b>{section_name}</b>\n"
        f"📝 Вопросов: {total_q} | 🎫 Билетов: {total_t}\n\n"
        f"Выберите режим:",
        reply_markup=modes_kb(section),
        parse_mode="HTML"
    )
 
 
# ─── Выбор режима ─────────────────────────────────────────────────────────────
 
@router.callback_query(F.data.startswith("mode:"))
async def cb_select_mode(cb: CallbackQuery, state: FSMContext):
    _, section, mode = cb.data.split(":")
 
    if mode == "tickets":
        total_q = len(load_section(section))
        ticket_stats = await get_ticket_stats(cb.from_user.id, section)
        total_t = count_tickets(section)
        section_name = SECTIONS.get(section, section)
        await state.set_state(QuizStates.choosing_section)
        await cb.message.edit_text(
            f"🎫 <b>Билеты — {section_name}</b>\n"
            f"По {TICKET_SIZE} вопросов | Проходной балл: {PASS_PCT}%\n\n"
            f"✅ — сдан  ❌ — не сдан  📄 — не начат",
            reply_markup=tickets_kb(section, total_q, ticket_stats),
            parse_mode="HTML"
        )
        return
 
    user_id = cb.from_user.id
    wrong_ids = []
    if mode == "mistakes":
        wrong_ids = await get_wrong_question_ids(user_id, section)
 
    questions = get_questions(section, mode, wrong_ids)
 
    if not questions:
        await cb.answer("Нет вопросов! Сначала пройдите тренировку.", show_alert=True)
        return
 
    await state.set_state(QuizStates.in_quiz)
    await state.update_data(
        section=section, mode=mode,
        questions=questions, current_idx=0,
        correct_count=0, wrong_count=0,
        ticket_num=None,
        exam_start=time.time() if mode == "exam" else None,
    )
    await _send_question(cb, state, questions, 0)
 
 
# ─── Выбор билета ─────────────────────────────────────────────────────────────
 
@router.callback_query(F.data.startswith("ticket:"))
async def cb_select_ticket(cb: CallbackQuery, state: FSMContext):
    _, section, ticket_str = cb.data.split(":")
    ticket_num = int(ticket_str)
    questions = get_ticket_questions(section, ticket_num)
 
    await state.set_state(QuizStates.in_quiz)
    await state.update_data(
        section=section, mode="ticket",
        questions=questions, current_idx=0,
        correct_count=0, wrong_count=0,
        ticket_num=ticket_num,
        exam_start=None,
    )
    section_name = SECTIONS.get(section, section)
    await cb.message.edit_text(
        f"🎫 <b>Билет №{ticket_num}</b> — {section_name}\n"
        f"📝 {len(questions)} вопросов | Проходной балл: {PASS_PCT}%\n\n"
        f"Начинаем!",
        parse_mode="HTML"
    )
    await _send_question(cb, state, questions, 0)
 
 
# ─── Ответ на вопрос ──────────────────────────────────────────────────────────
 
@router.callback_query(F.data.startswith("answer:"))
async def cb_answer(cb: CallbackQuery, state: FSMContext):
    _, q_idx_str, choice_str = cb.data.split(":")
    q_idx = int(q_idx_str)
    choice = int(choice_str)
 
    data = await state.get_data()
    if q_idx != data["current_idx"]:
        await cb.answer("Вы уже ответили!", show_alert=False)
        return
 
    questions = data["questions"]
    mode = data["mode"]
    section = data["section"]
 
    if mode == "exam" and data.get("exam_start"):
        if time.time() - data["exam_start"] > EXAM_DURATION:
            await _finish_quiz(cb, state, data, timeout=True)
            return
 
    q = questions[q_idx]
    is_correct = (choice == q["correct"])
    await save_answer(cb.from_user.id, q["id"], section, is_correct, mode)
 
    correct_count = data["correct_count"] + (1 if is_correct else 0)
    wrong_count = data["wrong_count"] + (0 if is_correct else 1)
    await state.update_data(correct_count=correct_count, wrong_count=wrong_count)
 
    options = q["options"]
    lines = []
    for i, opt in enumerate(options):
        if i == q["correct"] and i == choice:
            lines.append(f"✅ <b>{OPTION_LABELS[i]}. {opt}</b>")
        elif i == q["correct"]:
            lines.append(f"✅ <b>{OPTION_LABELS[i]}. {opt}</b>")
        elif i == choice:
            lines.append(f"❌ {OPTION_LABELS[i]}. {opt}")
        else:
            lines.append(f"▫️ {OPTION_LABELS[i]}. {opt}")
 
    ticket_info = f" | Билет №{data['ticket_num']}" if data.get("ticket_num") else ""
    result_emoji = "✅ Верно!" if is_correct else "❌ Неверно!"
    text = (
        f"<b>Вопрос {q_idx + 1}/{len(questions)}{ticket_info}</b>\n\n"
        f"{q['question']}\n\n"
        + "\n".join(lines)
        + f"\n\n{result_emoji}"
        + (f"\n📖 <i>{q.get('source','')}</i>" if q.get("source") else "")
    )
 
    await state.update_data(current_idx=q_idx)
    await cb.message.edit_text(text, parse_mode="HTML", reply_markup=next_question_kb())
 
 
# ─── Следующий вопрос ─────────────────────────────────────────────────────────
 
@router.callback_query(F.data == "next_question")
async def cb_next_question(cb: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    next_idx = data["current_idx"] + 1
 
    if data["mode"] == "exam" and data.get("exam_start"):
        if time.time() - data["exam_start"] > EXAM_DURATION:
            await _finish_quiz(cb, state, data, timeout=True)
            return
 
    if next_idx >= len(data["questions"]):
        await _finish_quiz(cb, state, data)
        return
 
    await state.update_data(current_idx=next_idx)
    await _send_question(cb, state, data["questions"], next_idx)
 
 
# ─── Повтор ───────────────────────────────────────────────────────────────────
 
@router.callback_query(F.data == "repeat_section")
async def cb_repeat(cb: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    section = data.get("section", "base")
    mode = data.get("mode", "train")
    ticket_num = data.get("ticket_num")
 
    if mode == "ticket" and ticket_num:
        questions = get_ticket_questions(section, ticket_num)
    else:
        wrong_ids = []
        if mode == "mistakes":
            wrong_ids = await get_wrong_question_ids(cb.from_user.id, section)
        questions = get_questions(section, mode, wrong_ids)
 
    await state.update_data(
        questions=questions, current_idx=0,
        correct_count=0, wrong_count=0,
        exam_start=time.time() if mode == "exam" else None,
    )
    await _send_question(cb, state, questions, 0)
 
 
# ─── Вспомогательные ──────────────────────────────────────────────────────────
 
async def _send_question(cb: CallbackQuery, state: FSMContext, questions: list, idx: int):
    data = await state.get_data()
    mode = data["mode"]
    q = questions[idx]
 
    timer_text = ""
    if mode == "exam" and data.get("exam_start"):
        remaining = max(0, int(EXAM_DURATION - (time.time() - data["exam_start"])))
        timer_text = f"⏱ Осталось: <b>{remaining//60:02d}:{remaining%60:02d}</b>\n\n"
 
    ticket_info = f" | 🎫 Билет №{data['ticket_num']}" if data.get("ticket_num") else ""
 
    # Варианты ответов полностью в тексте сообщения
    options_text = "\n".join(
        f"{OPTION_LABELS[i]}. {opt}"
        for i, opt in enumerate(q["options"])
    )
 
    text = (
        f"{timer_text}"
        f"<b>Вопрос {idx+1}/{len(questions)}{ticket_info}</b>\n"
        f"✅ {data['correct_count']}  ❌ {data['wrong_count']}\n\n"
        f"{q['question']}\n\n"
        f"{options_text}"
    )
    await cb.message.edit_text(text, reply_markup=answer_kb(q["options"], idx), parse_mode="HTML")
 
 
async def _finish_quiz(cb: CallbackQuery, state: FSMContext, data: dict, timeout: bool = False):
    section = data["section"]
    mode = data["mode"]
    correct = data["correct_count"]
    wrong = data["wrong_count"]
    total = correct + wrong
    pct = round(correct / total * 100) if total else 0
    passed = pct >= PASS_PCT
    ticket_num = data.get("ticket_num")
 
    section_name = SECTIONS.get(section, section)
    grade = ("🏆 Отлично!" if pct >= 90 else
             "✅ Хорошо" if pct >= 75 else
             "⚠️ Удовлетворительно" if pct >= 60 else
             "❌ Нужно повторить")
 
    time_text = ""
    if mode == "exam":
        elapsed = int(time.time() - (data.get("exam_start") or time.time()))
        await save_exam_session(cb.from_user.id, section, total, correct, elapsed)
        time_text = f"⏱ Затрачено: {elapsed//60} мин {elapsed%60} сек\n"
 
    if mode == "ticket" and ticket_num:
        await save_ticket_result(cb.from_user.id, section, ticket_num, correct, total)
        title = f"🎫 Билет №{ticket_num} — {section_name}"
        keyboard = ticket_finish_kb(section)
    else:
        title = f"📊 Результат — {section_name}"
        keyboard = finish_kb()
 
    timeout_text = "⏰ <b>Время вышло!</b>\n\n" if timeout else ""
    text = (
        f"{timeout_text}"
        f"<b>{title}</b>\n\n"
        f"✅ Правильно: {correct} из {total}\n"
        f"❌ Неверно: {wrong}\n"
        f"📈 Результат: <b>{pct}%</b>\n"
        f"{time_text}"
        f"{'✅ Билет сдан!' if mode=='ticket' and passed else '❌ Билет не сдан' if mode=='ticket' else ''}\n\n"
        f"{grade}\n"
        f"{'🎉 Проходной балл преодолён!' if passed else '⚠️ Проходной балл — 75%'}"
    )
 
    await state.clear()
    await cb.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")