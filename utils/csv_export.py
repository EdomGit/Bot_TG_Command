import csv
import io
from typing import Iterable, Tuple


def build_tasks_csv(tasks: Iterable[Tuple[int, str, str, str, str]]) -> bytes:
    """
    Формирует CSV-файл со списком задач прямо в памяти (без сохранения на диск).
    Возвращает байты в кодировке UTF-8 с BOM (utf-8-sig),
    чтобы русские буквы корректно открывались в Excel.
    """
    output = io.StringIO(newline="")
    # Используем точку с запятой как разделитель, чтобы Excel корректно разбивал столбцы
    writer = csv.writer(output, delimiter=";")

    # Первая строка — заголовки столбцов
    writer.writerow(["id", "text", "user", "created_at", "Статус"])

    # Записываем каждую задачу отдельной строкой
    for task in tasks:
        writer.writerow(task)

    # Превращаем текст в байты для отправки через Telegram
    return output.getvalue().encode("utf-8-sig")
