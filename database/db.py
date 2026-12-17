import sqlite3
from datetime import datetime
from typing import List, Tuple

from config import DB_PATH


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """Создает и возвращает подключение к базе данных SQLite."""
    return sqlite3.connect(db_path)


def init_db(db_path: str = DB_PATH) -> None:
    """
    Инициализирует базу данных:
    создает таблицу tasks, если она еще не существует.
    """
    conn = get_connection(db_path)
    try:
        with conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    user TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
    finally:
        # Явно закрываем соединение, чтобы не оставлять файл БД заблокированным
        conn.close()


def add_task(text: str, user: str, db_path: str = DB_PATH) -> int:
    """
    Добавляет новую задачу в таблицу tasks.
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
                "INSERT INTO tasks (text, user, created_at) VALUES (?, ?, ?)",
                (text, user, created_at),
            )
            return cursor.lastrowid
    finally:
        conn.close()


def get_all_tasks(db_path: str = DB_PATH) -> List[Tuple[int, str, str, str]]:
    """
    Возвращает список всех задач из базы данных.
    Каждая задача — это кортеж: (id, text, user, created_at).
    """
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT id, text, user, created_at FROM tasks ORDER BY id ASC")
        return cursor.fetchall()
    finally:
        conn.close()
