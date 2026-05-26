import json
import math
import os
import random
from pathlib import Path

_cache: dict[str, list[dict]] = {}
QUESTIONS_DIR = Path(__file__).parent / "questions"
TICKET_SIZE = 20


def load_section(section: str) -> list[dict]:
    if section in _cache:
        return _cache[section]
    path = QUESTIONS_DIR / f"{section}.json"
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    _cache[section] = data.get("questions", [])
    return _cache[section]


def count_tickets(section: str) -> int:
    return math.ceil(len(load_section(section)) / TICKET_SIZE)


def _shuffle_options(q: dict) -> dict:
    """Перемешивает варианты ответа, возвращает новый вопрос с правильным correct."""
    options = q["options"][:]
    correct_text = options[q["correct"]]
    random.shuffle(options)
    return {**q, "options": options, "correct": options.index(correct_text)}


def get_ticket_questions(section: str, ticket_num: int) -> list[dict]:
    """Фиксированные вопросы билета (порядок постоянный), ответы перемешаны."""
    all_q = load_section(section)
    start = (ticket_num - 1) * TICKET_SIZE
    end = start + TICKET_SIZE
    ticket_q = all_q[start:end]
    return [_shuffle_options(q) for q in ticket_q]


def get_questions(section: str, mode: str,
                  wrong_ids: list[str] | None = None,
                  exam_count: int = 40) -> list[dict]:
    all_q = load_section(section)
    if mode == "mistakes" and wrong_ids:
        pool = [q for q in all_q if q["id"] in wrong_ids] or all_q
    elif mode == "exam":
        pool = random.sample(all_q, min(exam_count, len(all_q)))
    else:
        pool = list(all_q)
        random.shuffle(pool)
    return [_shuffle_options(q) for q in pool]
