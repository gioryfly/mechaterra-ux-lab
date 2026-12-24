"""Загрузка таблиц из папки data/ в базу данных."""
import csv
from pathlib import Path

from app.models import (Base, ClickEvent, Element, Screen, Session, SusAnswer,
                        Task, Tester, TestSession)

DATA = Path(__file__).resolve().parent.parent.parent / 'data'


def read_csv(name):
    with open(DATA / f'{name}.csv', encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))


def load_screens(db):
    for row in read_csv('screens'):
        db.add(Screen(
            id=row['screen_id'], name=row['screen'], title=row['title'], version=row['version'],
            width=int(row['width']), height=int(row['height']),
            image=f"/static/screens/{row['screen_id']}.png",
        ))
    db.flush()
    for row in read_csv('elements'):
        db.add(Element(
            id=row['element_id'], screen_id=row['screen_id'], key=row['key'],
            title=row['title'].replace(' (иконка)', ''),
            x=int(row['x']), y=int(row['y']), w=int(row['w']), h=int(row['h']),
        ))
    for row in read_csv('tasks'):
        db.add(Task(
            id=row['task_id'], screen_name=row['screen'], text=row['text'],
            target_path=row['target_path'], time_limit_s=int(row['time_limit_s']),
        ))
    db.flush()


def load_testers(db):
    for row in read_csv('testers'):
        db.add(Tester(
            id=row['tester_id'], group=row['group'], age=int(row['age']),
            coding_experience=row['coding_experience'], device=row['device'],
            version=row['version'], source='синтетика',
        ))
    db.flush()
    for row in read_csv('sus'):
        answers = {f'q{i}': int(row[f'q{i}']) for i in range(1, 11)}
        db.add(SusAnswer(tester_id=row['tester_id'], **answers))


def load_sessions(db):
    for row in read_csv('sessions'):
        db.add(TestSession(
            id=row['session_id'], tester_id=row['tester_id'], task_id=row['task_id'],
            screen_id=row['screen_id'], date=row['date'], finished=True,
            success=int(row['success']), time_s=float(row['time_s']), errors=int(row['errors']),
            gave_up=int(row['gave_up']), hints_used=int(row['hints_used']),
        ))
    db.flush()
    for row in read_csv('clicks'):
        db.add(ClickEvent(
            session_id=row['session_id'], click_no=int(row['click_no']), t_ms=int(row['t_ms']),
            x=int(row['x']), y=int(row['y']), element_id=row['element_id'] or None,
            is_correct=int(row['is_correct']),
        ))


def create_database():
    """Создаёт таблицы и при первом запуске заполняет их данными из CSV."""
    with Session() as db:
        Base.metadata.create_all(db.get_bind())
        if db.query(Screen).count() > 0:
            return
        load_screens(db)
        load_testers(db)
        load_sessions(db)
        db.commit()
