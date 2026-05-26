from aiogram import Router, F
from aiogram.types import CallbackQuery
from aiogram.fsm.context import FSMContext

from database import get_user_stats
from keyboards import stats_kb, SECTIONS
from questions_loader import count_tickets

router = Router()


@router.callback_query(F.data == "stats")
async def cb_stats(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    stats = await get_user_stats(cb.from_user.id)

    overall = stats["overall"]
    total = overall["total"]
    correct = overall["correct"]
    pct = round(correct / total * 100) if total else 0

    lines = [
        "📊 <b>Ваша статистика</b>\n",
        f"🔢 Всего ответов: {total}",
        f"✅ Правильных: {correct}",
        f"❌ Неверных: {total - correct}",
        f"📈 Общий результат: <b>{pct}%</b>\n",
        "<b>По разделам:</b>",
    ]

    for key, name in SECTIONS.items():
        s = stats["sections"].get(key)
        t_stat = stats["ticket_stats"].get(key)
        total_tickets = count_tickets(key)

        if s and s["total"] > 0:
            p = round(s["correct"] / s["total"] * 100)
            bar = _bar(p)
            lines.append(f"{name}")
            lines.append(f"   {bar} {p}% ({s['correct']}/{s['total']})")
        else:
            lines.append(f"{name}")
            lines.append(f"   ➖ Нет данных")

        if t_stat and total_tickets > 0:
            done = t_stat["done"]
            passed = t_stat["passed"]
            lines.append(f"   🎫 Билеты: {passed}/{done} сдано (из {total_tickets})")

    exams = stats.get("exams", [])
    if exams:
        lines.append("\n<b>Последние экзамены:</b>")
        for e in exams:
            ep = round(e["correct"] / e["total"] * 100) if e["total"] else 0
            sec_name = SECTIONS.get(e["section"], e["section"])
            mins = (e.get("duration_seconds") or 0) // 60
            icon = "✅" if ep >= 75 else "❌"
            lines.append(f"{icon} {sec_name}: {ep}% ({e['correct']}/{e['total']}, {mins} мин)")

    await cb.message.edit_text(
        "\n".join(lines),
        reply_markup=stats_kb(),
        parse_mode="HTML"
    )


def _bar(pct: int, length: int = 8) -> str:
    filled = round(pct / 100 * length)
    return "█" * filled + "░" * (length - filled)
