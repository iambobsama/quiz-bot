import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from dotenv import load_dotenv

from database import init_db
from handlers.menu import router as menu_router
from handlers.quiz import router as quiz_router
from handlers.stats import router as stats_router

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise ValueError("BOT_TOKEN не задан в переменных окружения!")

    bot = Bot(token=token)
    dp = Dispatcher(storage=MemoryStorage())

    await init_db()
    logger.info("База данных инициализирована")

    dp.include_router(menu_router)
    dp.include_router(quiz_router)
    dp.include_router(stats_router)

    logger.info("Бот запущен")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
