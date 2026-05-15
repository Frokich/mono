import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage

from database.db import init_db
from services.production import drill_collection_loop, factory_production_loop
from services.tax_system import maintenance_loop
from services.market import market_update_loop, market
from config import BOT_TOKEN
from handlers import routers as handlers_routers

async def main():
    # Настройка логирования
    logging.basicConfig(level=logging.INFO)
    
    # Инициализация базы данных
    await init_db()
    
    # Загрузка состояния рынка
    await market.load_state()
    logging.info("Рынок загружен")

    # Создание бота и диспетчера
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=None))
    dp = Dispatcher(storage=MemoryStorage())

    # Регистрация всех роутеров
    for r in handlers_routers:
        dp.include_router(r)
    logging.info(f"Зарегистрировано {len(handlers_routers)} роутеров")

    # Запуск фоновых задач
    drill_task = asyncio.create_task(
        drill_collection_loop(bot, interval_seconds=300),
        name="drill_collection"
    )
    
    factory_task = asyncio.create_task(
        factory_production_loop(bot, interval_seconds=300),
        name="factory_production"
    )
    
    tax_task = asyncio.create_task(
        maintenance_loop(bot, interval_seconds=24 * 60 * 60),  # Раз в сутки
        name="tax_system"
    )
    
    market_task = asyncio.create_task(
        market_update_loop(bot, interval_seconds=6 * 60 * 60),  # Каждые 6 часов
        name="market_update"
    )

    logging.info("Запущены фоновые задачи:")
    logging.info("- Сбор ресурсов с буров (раз в 5 мин)")
    logging.info("- Производство на заводах (раз в 5 мин)")
    logging.info("- Налоги и обслуживание (раз в 24 часа)")
    logging.info("- Обновление цен на рынке (раз в 6 часов)")

    try:
        # Запуск поллинга
        logging.info("Бот запущен и готов к работе")
        await dp.start_polling(bot)
    finally:
        # Отмена всех задач при остановке
        drill_task.cancel()
        factory_task.cancel()
        tax_task.cancel()
        market_task.cancel()
        
        # Ожидание завершения задач
        await asyncio.gather(
            drill_task, factory_task, tax_task, market_task,
            return_exceptions=True
        )
        logging.info("Бот остановлен")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("Бот остановлен пользователем")
    except Exception as e:
        logging.error(f"Критическая ошибка: {e}")