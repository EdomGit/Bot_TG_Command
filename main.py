import asyncio
import logging
import socket
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError
from aiogram.methods import GetUpdates
from aiogram.types import BotCommand

from config import BOT_TOKEN
from database import init_db
from handlers import start_router, tasks_router

logger = logging.getLogger(__name__)


async def retry_on_network_error(make_request, bot, method):
    """
    Повторяет запрос к Telegram API при временной сетевой ошибке.
    Для GetUpdates не применяем, так как polling уже делает повторы сам.
    """
    if isinstance(method, GetUpdates):
        return await make_request(bot, method)

    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        try:
            return await make_request(bot, method)
        except TelegramNetworkError as exc:
            if attempt == max_attempts:
                raise
            delay = attempt * 1.5
            logger.warning(
                "Сетевая ошибка при вызове %s (попытка %s/%s): %s. Повтор через %.1f с.",
                type(method).__name__,
                attempt,
                max_attempts,
                exc,
                delay,
            )
            await asyncio.sleep(delay)


async def set_bot_commands(bot: Bot) -> None:
    """Регистрирует список команд в меню Telegram (кнопка слева от поля ввода)."""
    commands = [
        BotCommand(command="start", description="Начать работу с ботом"),
        BotCommand(command="add", description="Добавить новую задачу"),
        BotCommand(command="take", description="Взять задачу в работу"),
        BotCommand(command="done", description="Выполнить задачу"),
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

    # Настраиваем HTTP-сессию:
    # - timeout=20, чтобы при сбое сети запрос не «висел» целую минуту;
    # - AF_INET (только IPv4), чтобы избежать зависаний IPv6 на Windows;
    # - middleware с автоповтором при кратковременных сбоях сети.
    session = AiohttpSession(timeout=20)
    session._connector_init["family"] = socket.AF_INET
    session.middleware(retry_on_network_error)

    # Инициализируем объект бота и диспетчер (он распределяет входящие сообщения)
    bot = Bot(token=BOT_TOKEN, session=session)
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
