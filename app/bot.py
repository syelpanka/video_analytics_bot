import os
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
import asyncpg
from dotenv import load_dotenv
from llm import ask_gigachat

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
DB_CONFIG = {
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME'),
    'host': os.getenv('DB_HOST'),
    'port': os.getenv('DB_PORT')
}

if not BOT_TOKEN:
    raise ValueError("No BOT_TOKEN in environment")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

logging.basicConfig(level=logging.INFO)

@dp.message(Command('start'))
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Привет! Я бот для аналитики видео.\n"
        "Задай вопрос на русском языке, например:\n"
        "- Сколько всего видео?\n"
        "- Сколько видео набрало больше 100000 просмотров?\n"
        "- На сколько просмотров выросли все видео 28 ноября 2025?"
    )

@dp.message(Command('stats'))
async def cmd_stats(message: types.Message):
    """Показывает общее количество видео (проверка связи с БД)"""
    try:
        conn = await asyncpg.connect(**DB_CONFIG)
        count = await conn.fetchval('SELECT COUNT(*) FROM videos')
        await conn.close()
        await message.answer(f"📊 Всего видео в базе: {count}")
    except Exception as e:
        logging.error(f"DB error: {e}")
        await message.answer("❌ Ошибка при обращении к базе данных.")

@dp.message()
async def handle_question(message: types.Message):
    await bot.send_chat_action(message.chat.id, action="typing")
    logging.info(f"Получен вопрос: {message.text}")

    sql = await ask_gigachat(message.text)
    logging.info(f"Получен SQL: {sql}")

    if not sql:
        logging.warning("SQL не сгенерирован")
        await message.answer("❌ Не удалось сгенерировать SQL-запрос. Попробуйте переформулировать вопрос.")
        return

    try:
        logging.info("Подключаюсь к БД...")
        conn = await asyncpg.connect(**DB_CONFIG)
        logging.info("Выполняю SQL...")
        result = await conn.fetchval(sql)
        logging.info(f"Результат SQL: {result}")
        await conn.close()

        if result is None:
            await message.answer("✅ Запрос выполнен, но результат отсутствует (возможно, ничего не найдено).")
        else:
            await message.answer(f"📊 Результат: {result}")
            logging.info("Ответ отправлен")
    except Exception as e:
        logging.error(f"Ошибка выполнения SQL: {e}", exc_info=True)
        await message.answer("❌ Ошибка при выполнении запроса к базе данных. Проверьте корректность вопроса.")

async def main():
    await dp.start_polling(bot)

if __name__ == '__main__':
    import asyncio
    asyncio.run(main())