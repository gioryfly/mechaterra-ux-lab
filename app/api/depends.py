"""Функции, которые FastAPI вызывает перед обработчиком страницы."""
from fastapi import Depends, HTTPException
from fastapi.templating import Jinja2Templates

from sqlalchemy import select

from app.models import Session, Task, Tester, TestSession

templates = Jinja2Templates(directory='templates')


def get_db():
    """Открывает сессию базы на время запроса и закрывает её после ответа."""
    db = Session()
    try:
        yield db
    finally:
        db.close()


def get_tasks(db):
    """Все задания по порядку номеров."""
    return sorted(db.scalars(select(Task)), key=lambda task: task.number)


def find_tester(tester_id: str, db=Depends(get_db)):
    tester = db.get(Tester, tester_id)
    if tester is None or tester.source != 'сайт':
        raise HTTPException(404, 'Тестер не найден')
    return tester


def find_session(session_id: str, db=Depends(get_db)):
    session = db.get(TestSession, session_id)
    if session is None:
        raise HTTPException(404, 'Прохождение не найдено')
    if session.finished:
        raise HTTPException(409, 'Задание уже завершено')
    return session
