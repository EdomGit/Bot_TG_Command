from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message

from database import add_task, get_all_tasks
from keyboards import get_cancel_keyboard, get_main_keyboard
from utils import build_tasks_csv

router = Router()


class AddTaskState(StatesGroup):
    """Состояния (FSM) для пошагового добавления задачи."""

    waiting_for_text = State()  # Бот ждет, пока пользователь напишет текст задачи


def _get_author_name(message: Message) -> str:
    """Возвращает @username пользователя или его имя, если username не задан."""
    if not message.from_user:
        return "Неизвестный"
    if message.from_user.username:
        return f"@{message.from_user.username}"
    return message.from_user.full_name


@router.message(Command("cancel"))
@router.message(F.text == "❌ Отмена")
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    """Отменяет текущее действие (например, ввод задачи)."""
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=get_main_keyboard())


@router.message(Command("add"))
async def cmd_add(message: Message, command: CommandObject, state: FSMContext) -> None:
    """
    Обрабатывает команду /add.
    Если текст написан сразу (например, «/add Купить кофе») — сохраняет задачу.
    Если просто «/add» — просит прислать текст следующим сообщением.
    """
    task_text = (command.args or "").strip()

    if task_text:
        author = _get_author_name(message)
        task_id = add_task(text=task_text, user=author)
        await message.answer(
            f"✅ Задача #{task_id} добавлена:\n{task_text}",
            reply_markup=get_main_keyboard(),
        )
        return

    # Переводим пользователя в состояние ожидания текста задачи
    await state.set_state(AddTaskState.waiting_for_text)
    await message.answer(
        "Напишите текст новой задачи:",
        reply_markup=get_cancel_keyboard(),
    )


@router.message(F.text == "➕ Добавить задачу")
async def btn_add(message: Message, state: FSMContext) -> None:
    """Запускает добавление задачи при нажатии на кнопку."""
    await state.set_state(AddTaskState.waiting_for_text)
    await message.answer(
        "Напишите текст новой задачи:",
        reply_markup=get_cancel_keyboard(),
    )


@router.message(AddTaskState.waiting_for_text)
async def process_task_text(message: Message, state: FSMContext) -> None:
    """Сохраняет текст задачи, который пользователь прислал после /add."""
    task_text = (message.text or "").strip()

    if not task_text:
        await message.answer("Пожалуйста, отправьте задачу обычным текстом.")
        return

    author = _get_author_name(message)
    task_id = add_task(text=task_text, user=author)

    # Сбрасываем состояние, чтобы бот снова работал в обычном режиме
    await state.clear()
    await message.answer(
        f"✅ Задача #{task_id} добавлена:\n{task_text}",
        reply_markup=get_main_keyboard(),
    )


@router.message(Command("list"))
@router.message(F.text == "📋 Список задач")
async def cmd_list(message: Message) -> None:
    """Выводит все задачи из базы данных."""
    tasks = get_all_tasks()

    if not tasks:
        await message.answer("Список задач пока пуст. Добавьте первую через /add!")
        return

    lines = ["📋 <b>Список задач:</b>"]
    for task_id, text, user, created_at in tasks:
        # escape экранирует спецсимволы (<, >, &), чтобы не сломалась HTML-разметка
        lines.append(
            f"{task_id}. {escape(text)}\n   👤 {escape(user)} | 🕒 {created_at}"
        )

    await message.answer("\n\n".join(lines), parse_mode="HTML")


@router.message(Command("list_csv"))
@router.message(F.text == "📄 Скачать CSV")
async def cmd_list_csv(message: Message) -> None:
    """Отправляет пользователю CSV-файл со всеми задачами."""
    tasks = get_all_tasks()

    if not tasks:
        await message.answer("Список задач пуст — выгружать пока нечего.")
        return

    csv_bytes = build_tasks_csv(tasks)
    document = BufferedInputFile(csv_bytes, filename="tasks.csv")

    await message.answer_document(
        document=document,
        caption="📄 Вот актуальный список задач в формате CSV.",
    )
