from html import escape

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import BufferedInputFile, Message

from database import (
    STATUS_DONE,
    STATUS_IN_PROGRESS,
    STATUS_NEW,
    add_task,
    get_all_tasks,
    update_task_status,
)
from keyboards import get_cancel_keyboard, get_main_keyboard
from utils import build_tasks_csv

router = Router()


class AddTaskState(StatesGroup):
    """Состояния (FSM) для пошагового добавления задачи."""

    waiting_for_text = State()  # Бот ждет, пока пользователь напишет текст задачи


class TaskStatusState(StatesGroup):
    """Состояния (FSM) для пошаговой смены статуса задачи."""

    waiting_for_task_id = State()  # Бот ждет номер (ID) задачи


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
            f"✅ Задача #{task_id} добавлена (статус: {STATUS_NEW}):\n{task_text}",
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
        f"✅ Задача #{task_id} добавлена (статус: {STATUS_NEW}):\n{task_text}",
        reply_markup=get_main_keyboard(),
    )


async def _start_status_change(
    message: Message, state: FSMContext, target_status: str
) -> None:
    """Просит пользователя указать ID задачи для смены статуса."""
    await state.set_state(TaskStatusState.waiting_for_task_id)
    await state.update_data(target_status=target_status)
    await message.answer(
        f"Введите номер (ID) задачи, чтобы установить статус «{target_status}»:",
        reply_markup=get_cancel_keyboard(),
    )


async def _apply_status_change(
    message: Message, state: FSMContext, raw_id: str, target_status: str
) -> None:
    """Проверяет введенный ID и обновляет статус задачи в базе данных."""
    if not raw_id.isdigit() or int(raw_id) <= 0:
        await message.answer("Номер задачи должен быть положительным числом. Например: 1")
        return

    task_id = int(raw_id)
    updated = update_task_status(task_id=task_id, status=target_status)

    if not updated:
        await message.answer(f"Задача #{task_id} не найдена. Попробуйте другой номер.")
        return

    await state.clear()
    await message.answer(
        f"🔄 Статус задачи #{task_id} изменен на «{target_status}».",
        reply_markup=get_main_keyboard(),
    )


@router.message(Command("take"))
async def cmd_take(message: Message, command: CommandObject, state: FSMContext) -> None:
    """Берет задачу в работу: «/take 1» или пошагово по команде «/take»."""
    raw_id = (command.args or "").strip()
    if raw_id:
        await _apply_status_change(message, state, raw_id, STATUS_IN_PROGRESS)
        return
    await _start_status_change(message, state, STATUS_IN_PROGRESS)


@router.message(F.text == "▶️ Взять в работу")
async def btn_take(message: Message, state: FSMContext) -> None:
    """Запускает перевод задачи в статус «В работе» по кнопке."""
    await _start_status_change(message, state, STATUS_IN_PROGRESS)


@router.message(Command("done"))
async def cmd_done(message: Message, command: CommandObject, state: FSMContext) -> None:
    """Помечает задачу выполненной: «/done 1» или пошагово по команде «/done»."""
    raw_id = (command.args or "").strip()
    if raw_id:
        await _apply_status_change(message, state, raw_id, STATUS_DONE)
        return
    await _start_status_change(message, state, STATUS_DONE)


@router.message(F.text == "✅ Выполнить задачу")
async def btn_done(message: Message, state: FSMContext) -> None:
    """Запускает перевод задачи в статус «Выполнена» по кнопке."""
    await _start_status_change(message, state, STATUS_DONE)


@router.message(TaskStatusState.waiting_for_task_id)
async def process_task_id(message: Message, state: FSMContext) -> None:
    """Принимает ID задачи, который пользователь ввел после /take или /done."""
    data = await state.get_data()
    target_status = data.get("target_status", STATUS_IN_PROGRESS)
    raw_id = (message.text or "").strip()
    await _apply_status_change(message, state, raw_id, target_status)


@router.message(Command("list"))
@router.message(F.text == "📋 Список задач")
async def cmd_list(message: Message) -> None:
    """Выводит все задачи из базы данных."""
    tasks = get_all_tasks()

    if not tasks:
        await message.answer("Список задач пока пуст. Добавьте первую через /add!")
        return

    lines = ["📋 <b>Список задач:</b>"]
    for task_id, text, user, created_at, status in tasks:
        # escape экранирует спецсимволы (<, >, &), чтобы не сломалась HTML-разметка
        lines.append(
            f"{task_id}. {escape(text)}\n"
            f"   📌 {escape(status)} | 👤 {escape(user)} | 🕒 {created_at}"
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
