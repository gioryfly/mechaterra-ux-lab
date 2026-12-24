"""Прохождение теста: анкета участника, задания, опрос SUS."""
import datetime
import secrets
from typing import Literal

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import select

from app.api.depends import find_session, find_tester, get_db, templates
from app.models import Screen, SusAnswer, Task, Tester, TestSession
from app.schemas import ClickIn, ClickOut, FinishIn, SessionIn, SusForm

router = APIRouter(tags=['Прохождение теста'])

SUS_QUESTIONS = [
    'Я хотел бы пользоваться этим интерфейсом часто',
    'Интерфейс показался мне слишком сложным',
    'Интерфейсом было легко пользоваться',
    'Мне понадобилась бы помощь, чтобы разобраться',
    'Части интерфейса хорошо сочетаются друг с другом',
    'В интерфейсе слишком много нелогичного',
    'Большинство людей быстро научится им пользоваться',
    'Пользоваться интерфейсом было неудобно',
    'Я чувствовал себя уверенно',
    'Мне пришлось бы многому научиться, чтобы начать',
]


def choose_version(db):
    """Даёт новому тестеру версию, которую прошло меньше людей."""
    versions = db.scalars(select(Tester.version).where(Tester.source == 'сайт')).all()
    if versions.count('A') <= versions.count('B'):
        return 'A'
    return 'B'


def get_plan(db, tester):
    """Список пар (задание, экран), которые доступны тестеру в его версии."""
    screens = {}
    for screen in db.scalars(select(Screen).where(Screen.version == tester.version)):
        screens[screen.name] = screen

    plan = []
    for task in db.scalars(select(Task).order_by(Task.id)):
        screen = screens.get(task.screen_name)
        if screen is not None and screen.supports(task):
            plan.append((task, screen))
    return plan


@router.get('/test', response_class=HTMLResponse)
def start_page(request: Request):
    return templates.TemplateResponse(request=request, name='test_start.html', context={})


@router.post('/test')
def start_test(
    age: int = Form(ge=7, le=99),
    coding_experience: Literal['нет', 'Scratch', 'текстовый язык'] = Form(),
    device: Literal['телефон', 'планшет', 'компьютер'] = Form(),
    db=Depends(get_db),
):
    tester = Tester(
        id=secrets.token_hex(8),    # случайный id нельзя угадать и открыть чужой тест
        group=Tester.group_by_age(age), age=age, coding_experience=coding_experience,
        device=device, version=choose_version(db), source='сайт',
    )
    db.add(tester)
    db.commit()
    return RedirectResponse(f'/test/{tester.id}', status_code=303)


@router.get('/test/{tester_id}', response_class=HTMLResponse)
def task_page(request: Request, tester=Depends(find_tester), db=Depends(get_db)):
    """Показывает первое невыполненное задание."""
    if tester.sus is not None:
        return RedirectResponse(f'/test/{tester.id}/done', status_code=303)

    done = [session.task_id for session in tester.sessions if session.finished]
    plan = get_plan(db, tester)
    for number, (task, screen) in enumerate(plan, start=1):
        if task.id not in done:
            return templates.TemplateResponse(request=request, name='test_task.html', context={
                'tester': tester, 'task': task, 'screen': screen,
                'number': number, 'total': len(plan),
            })
    return RedirectResponse(f'/test/{tester.id}/sus', status_code=303)


@router.get('/test/{tester_id}/sus', response_class=HTMLResponse)
def sus_page(request: Request, tester=Depends(find_tester)):
    if tester.sus is not None:
        return RedirectResponse(f'/test/{tester.id}/done', status_code=303)
    return templates.TemplateResponse(request=request, name='test_sus.html', context={
        'tester': tester, 'questions': SUS_QUESTIONS,
    })


@router.post('/test/{tester_id}/sus')
def save_sus(answers: SusForm = Form(), tester=Depends(find_tester), db=Depends(get_db)):
    if tester.sus is not None:
        raise HTTPException(409, 'Анкета уже заполнена')
    db.add(SusAnswer(tester_id=tester.id, **answers.model_dump()))
    db.commit()
    return RedirectResponse(f'/test/{tester.id}/done', status_code=303)


@router.get('/test/{tester_id}/done', response_class=HTMLResponse)
def done_page(request: Request, tester=Depends(find_tester)):
    if tester.sus is None:
        return RedirectResponse(f'/test/{tester.id}', status_code=303)
    sessions = [session for session in tester.sessions if session.finished]
    sessions.sort(key=lambda session: session.task_id)
    return templates.TemplateResponse(request=request, name='test_done.html', context={
        'tester': tester, 'sessions': sessions,
        'success': sum(session.success for session in sessions),
        'time': round(sum(session.time_s for session in sessions), 1),
        'errors': sum(session.errors for session in sessions),
    })


# ---------- API: сюда обращается JavaScript со страницы задания

@router.post('/api/sessions', status_code=201)
def create_session(data: SessionIn, db=Depends(get_db)):
    tester = find_tester(data.tester_id, db)
    for session in tester.sessions:
        if session.task_id == data.task_id:
            if session.finished:
                raise HTTPException(409, 'Задание уже завершено')
            db.delete(session)      # страницу обновили: попытка начинается заново

    for task, screen in get_plan(db, tester):
        if task.id == data.task_id:
            session = TestSession(
                id=secrets.token_hex(8), tester_id=tester.id, task_id=task.id,
                screen_id=screen.id, date=str(datetime.date.today()),
            )
            db.add(session)
            db.commit()
            return {'id': session.id}
    raise HTTPException(404, 'Задание не найдено')


@router.post('/api/sessions/{session_id}/clicks', response_model=ClickOut)
def add_click(click: ClickIn, session=Depends(find_session), db=Depends(get_db)):
    if click.x > session.screen.width or click.y > session.screen.height:
        raise HTTPException(422, 'Клик за пределами экрана')
    is_correct = session.add_click(click.x, click.y, click.t_ms)
    db.commit()
    return {'is_correct': is_correct, 'step': session.step,
            'finished': session.finished, 'success': session.success}


@router.post('/api/sessions/{session_id}/hint')
def get_hint(session=Depends(find_session), db=Depends(get_db)):
    hint = session.get_hint()
    db.commit()
    return {'hint': hint}


@router.post('/api/sessions/{session_id}/finish')
def finish_session(data: FinishIn, session=Depends(find_session), db=Depends(get_db)):
    """Тестер сдался или закончилось время."""
    session.finish(data.t_ms, success=False, gave_up=data.gave_up)
    db.commit()
    return {'finished': True}
