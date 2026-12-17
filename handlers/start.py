from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from keyboards import get_main_keyboard

# Router объединяет обработчики команд, чтобы потом подключить их в main.py
router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    """Обрабатывает команду /start и приветствует пользователя."""
    user_name = message.from_user.first_name if message.from_user else "коллега"

    welcome_text = (
        f"Привет, {user_name}! 👋\n\n"
        "Я бот для командной работы — помогаю вести общий список задач.\n\n"
        "Доступные команды:\n"
        "• /add <текст> — добавить новую задачу\n"
        "• /take <id> — взять задачу в работу\n"
        "• /done <id> — выполнить задачу\n"
        "• /list — показать все задачи\n"
        "• /list_csv — скачать список задач в формате CSV\n\n"
        "Можно также пользоваться кнопками ниже 👇"
    )

    await message.answer(welcome_text, reply_markup=get_main_keyboard())
