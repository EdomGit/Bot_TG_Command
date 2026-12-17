import os
from dotenv import load_dotenv

# Загружаем переменные окружения из файла .env (если он существует)
load_dotenv()

# Токен Telegram-бота (берем из переменной BOT_TOKEN в .env)
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Имя/путь к файлу базы данных SQLite
DB_PATH = os.getenv("DB_PATH", "tasks.db")
