import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import pytz

from config import BOT_TOKEN, MOSCOW_TZ, LOG_CHAT_ID
from database import db
from handlers import routers
from middlewares.auth import AuthMiddleware

# Настройка логов
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Регистрация middleware
dp.message.middleware(AuthMiddleware())
dp.callback_query.middleware(AuthMiddleware())

# Регистрация всех роутеров
for router in routers:
    dp.include_router(router)

# Ежедневный сброс статистики в 00:00 MSK
async def reset_daily_stats():
    logger.info("Сброс ежедневной статистики...")
    db.reset_daily_stats()
    try:
        await bot.send_message(LOG_CHAT_ID, "📊 <b>Ежедневная статистика сброшена</b>", parse_mode="HTML")
    except:
        pass

async def on_startup():
    logger.info("Бот запущен!")
    try:
        await bot.send_message(LOG_CHAT_ID, "🤖 <b>Бот успешно запущен!</b>", parse_mode="HTML")
    except:
        pass

async def on_shutdown():
    logger.info("Бот остановлен!")
    try:
        await bot.send_message(LOG_CHAT_ID, "🛑 <b>Бот остановлен</b>", parse_mode="HTML")
    except:
        pass

async def main():
    scheduler = AsyncIOScheduler(timezone=pytz.timezone(MOSCOW_TZ))
    scheduler.add_job(reset_daily_stats, 'cron', hour=0, minute=0)
    scheduler.start()
    
    await on_startup()
    
    await bot.delete_webhook(drop_pending_updates=True)
    try:
        await dp.start_polling(bot)
    finally:
        await on_shutdown()

if __name__ == "__main__":
    asyncio.run(main())