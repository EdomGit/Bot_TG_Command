import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand

from config import BOT_TOKEN
from database import init_db
from handlers import start_router, tasks_router


async def set_bot_commands(bot: Bot) -> None:
    """Регистрирует список команд в меню Telegram (кнопка слева от поля ввода)."""
    commands = [
        BotCommand(command="start", description="Начать работу с ботом"),
        BotCommand(command="add", description="Добавить новую задачу"),
        BotCommand(command="list", description="Показать все задачи"),
        BotCommand(command="list_csv", description="Скачать задачи в CSV"),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    """Точка входа: настраивает и запускает бота."""
    # Проверяем, что пользователь указал токен бота в файле .env
    if not BOT_TOKEN:
        print("Ошибка: не найден BOT_TOKEN. Создайте файл .env и укажите токен бота.")
        sys.exit(1)

    # Включаем вывод логов в консоль, чтобы видеть события бота
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    )

    # Создаем базу данных и таблицу tasks при первом запуске
    init_db()

    # Инициализируем объект бота и диспетчер (он распределяет входящие сообщения)
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    # Подключаем роутеры с обработчиками команд
    dp.include_router(start_router)
    dp.include_router(tasks_router)

    # Устанавливаем подсказки команд в меню Telegram
    await set_bot_commands(bot)

    # Запускаем опрос серверов Telegram (long polling)
    print("Бот запущен! Нажмите Ctrl+C для остановки.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот остановлен.")
