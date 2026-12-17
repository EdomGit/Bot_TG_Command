import sqlite3
from datetime import datetime
from typing import List, Tuple

from config import DB_PATH

# Возможные статусы задачи
STATUS_NEW = "Новая"
STATUS_IN_PROGRESS = "В работе"
STATUS_DONE = "Выполнена"


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Создает и возвращает подключение к базе данных SQLite."""
    return sqlite3.connect(db_path)


def init_db(db_path: str = DB_PATH) -> None:
    """
    Инициализирует базу данных:
    создает таблицу tasks, если она еще не существует,
    и добавляет столбец status в уже существующую таблицу (если его нет).
    """
    conn = get_connection(db_path)
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute(
                f"""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    user TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT '{STATUS_NEW}'
                )
                """
            )
            # Проверяем список столбцов для совместимости со старой базой данных
            cursor.execute("PRAGMA table_info(tasks)")
            columns = {row[1] for row in cursor.fetchall()}
            if "status" not in columns:
                cursor.execute(
                    f"ALTER TABLE tasks ADD COLUMN status TEXT NOT NULL DEFAULT '{STATUS_NEW}'"
                )
    finally:
        # Явно закрываем соединение, чтобы не оставлять файл БД заблокированным
        conn.close()


def add_task(text: str, user: str, db_path: str = DB_PATH) -> int:
    """
    Добавляет новую задачу в таблицу tasks со статусом «Новая».
    Возвращает ID созданной задачи.
    """
    # Сохраняем текущую дату и время в удобном текстовом формате
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_connection(db_path)
    try:
        with conn:
            cursor = conn.cursor()
            # Используем ? вместо f-строк, чтобы защититься от SQL-инъекций
            cursor.execute(
                "INSERT INTO tasks (text, user, created_at, status) VALUES (?, ?, ?, ?)",
                (text, user, created_at, STATUS_NEW),
            )
            return cursor.lastrowid
    finally:
        conn.close()


def get_all_tasks(db_path: str = DB_PATH) -> List[Tuple[int, str, str, str, str]]:
    """
    Возвращает список всех задач из базы данных.
    Каждая задача — это кортеж: (id, text, user, created_at, status).
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, text, user, created_at, status FROM tasks ORDER BY id ASC"
        )
        return cursor.fetchall()
    finally:
        conn.close()


def update_task_status(task_id: int, status: str, db_path: str = DB_PATH) -> bool:
    """
    Меняет статус задачи по её ID.
    Возвращает True, если задача найдена и обновлена, иначе False.
    """
    conn = get_connection(db_path)
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE tasks SET status = ? WHERE id = ?",
                (status, task_id),
            )
            return cursor.rowcount > 0
    finally:
        conn.close()
