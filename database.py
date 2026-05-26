import os
import aiosqlite

DB_PATH = os.getenv("DB_PATH", "quiz_bot.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id    INTEGER PRIMARY KEY,
                username   TEXT,
                first_name TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS answers (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                question_id TEXT    NOT NULL,
                section     TEXT    NOT NULL,
                is_correct  INTEGER NOT NULL,
                mode        TEXT    NOT NULL,
                answered_at TEXT    DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS exam_sessions (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id          INTEGER NOT NULL,
                section          TEXT    NOT NULL,
                total            INTEGER NOT NULL,
                correct          INTEGER NOT NULL,
                duration_seconds INTEGER,
                completed_at     TEXT    DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS ticket_results (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id      INTEGER NOT NULL,
                section      TEXT    NOT NULL,
                ticket_num   INTEGER NOT NULL,
                correct      INTEGER NOT NULL,
                total        INTEGER NOT NULL,
                passed       INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT    DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.commit()


async def ensure_user(user_id: int, username: str, first_name: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, first_name) VALUES (?, ?, ?)",
            (user_id, username or "", first_name or ""),
        )
        await db.commit()


async def save_answer(user_id: int, question_id: str, section: str, is_correct: bool, mode: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO answers (user_id, question_id, section, is_correct, mode) VALUES (?, ?, ?, ?, ?)",
            (user_id, question_id, section, int(is_correct), mode),
        )
        await db.commit()


async def save_exam_session(user_id: int, section: str, total: int, correct: int, duration: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO exam_sessions (user_id, section, total, correct, duration_seconds) VALUES (?, ?, ?, ?, ?)",
            (user_id, section, total, correct, duration),
        )
        await db.commit()


async def save_ticket_result(user_id: int, section: str, ticket_num: int, correct: int, total: int):
    passed = 1 if (correct / total * 100) >= 75 else 0
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO ticket_results (user_id, section, ticket_num, correct, total, passed) VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, section, ticket_num, correct, total, passed),
        )
        await db.commit()


async def get_ticket_stats(user_id: int, section: str) -> dict:
    """Возвращает {ticket_num: {'best_pct': int, 'attempts': int, 'passed': bool}}"""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """
            SELECT ticket_num,
                   COUNT(*) as attempts,
                   MAX(CAST(correct AS REAL)/total*100) as best_pct,
                   MAX(passed) as ever_passed
            FROM ticket_results
            WHERE user_id = ? AND section = ?
            GROUP BY ticket_num
            """,
            (user_id, section),
        ) as cur:
            rows = await cur.fetchall()
    result = {}
    for row in rows:
        result[row[0]] = {
            "attempts": row[1],
            "best_pct": int(row[2]) if row[2] else 0,
            "passed": bool(row[3]),
        }
    return result


async def get_user_stats(user_id: int) -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        async with db.execute(
            "SELECT section, COUNT(*) as total, SUM(is_correct) as correct FROM answers WHERE user_id = ? GROUP BY section",
            (user_id,),
        ) as cur:
            rows = await cur.fetchall()

        sections = {}
        for row in rows:
            sections[row["section"]] = {
                "total": row["total"],
                "correct": row["correct"] or 0,
            }

        async with db.execute(
            "SELECT COUNT(*) as total, SUM(is_correct) as correct FROM answers WHERE user_id = ?",
            (user_id,),
        ) as cur:
            overall = await cur.fetchone()

        async with db.execute(
            "SELECT section, total, correct, duration_seconds, completed_at FROM exam_sessions WHERE user_id = ? ORDER BY completed_at DESC LIMIT 5",
            (user_id,),
        ) as cur:
            exams = await cur.fetchall()

        # Статистика по билетам
        async with db.execute(
            "SELECT section, COUNT(DISTINCT ticket_num) as done, SUM(passed) as passed FROM ticket_results WHERE user_id = ? GROUP BY section",
            (user_id,),
        ) as cur:
            ticket_rows = await cur.fetchall()

        ticket_stats = {}
        for row in ticket_rows:
            ticket_stats[row["section"]] = {"done": row["done"], "passed": row["passed"] or 0}

    return {
        "overall": {"total": overall["total"] or 0, "correct": overall["correct"] or 0},
        "sections": sections,
        "exams": [dict(e) for e in exams],
        "ticket_stats": ticket_stats,
    }


async def get_wrong_question_ids(user_id: int, section: str) -> list[str]:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT question_id FROM answers WHERE user_id = ? AND section = ? AND is_correct = 0 GROUP BY question_id",
            (user_id, section),
        ) as cur:
            rows = await cur.fetchall()
        return [r[0] for r in rows]
