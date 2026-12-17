from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


def get_main_keyboard() -> ReplyKeyboardMarkup:
    """
    Создает основную клавиатуру с кнопками под полем ввода.
    Нажатие на кнопку отправляет соответствующий текст в чат.
    """
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить задачу")],
            [
                KeyboardButton(text="▶️ Взять в работу"),
                KeyboardButton(text="✅ Выполнить задачу"),
            ],
            [
                KeyboardButton(text="📋 Список задач"),
                KeyboardButton(text="📄 Скачать CSV"),
            ],
        ],
        resize_keyboard=True,  # Подгоняем размер кнопок под экран
    )


def get_cancel_keyboard() -> ReplyKeyboardMarkup:
    """Клавиатура с одной кнопкой «Отмена» на время ввода новой задачи."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Отмена")]],
        resize_keyboard=True,
    )
