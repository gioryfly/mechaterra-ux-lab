import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()


def make_engine(path):
    engine = create_engine(f'sqlite:///{path}')

    # включаем проверку внешних ключей
    @event.listens_for(engine, 'connect')
    def enable_foreign_keys(connection, record):
        connection.execute('PRAGMA foreign_keys = ON')

    return engine


Session = sessionmaker(bind=make_engine(os.environ.get('DB_PATH', 'ux_lab.db')))
