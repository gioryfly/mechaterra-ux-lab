import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

# Путь к файлу базы можно поменять переменной окружения (нужно для тестов).
DB_PATH = os.environ.get('DB_PATH', 'ux_lab.db')

Base = declarative_base()
engine = create_engine(f'sqlite:///{DB_PATH}')


# SQLite проверяет внешние ключи только после этой команды.
@event.listens_for(engine, 'connect')
def enable_foreign_keys(connection, record):
    connection.execute('PRAGMA foreign_keys = ON')


Session = sessionmaker(bind=engine)
