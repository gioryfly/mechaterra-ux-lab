"""Раздел команды: свои макеты, элементы на них и задания."""
import io
import os
import secrets
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from matplotlib.image import imread
from sqlalchemy import select

from app.api.depends import get_db, get_tasks, templates
from app.models import Element, Screen, Task, TestSession

router = APIRouter(prefix='/screens', tags=['Макеты'])

UPLOADS = Path('static/uploads')
MAX_SIZE = 5 * 1024 * 1024      # 5 МБ
IMAGE_TYPES = {'image/png': 'png', 'image/jpeg': 'jpg'}


def check_code(code: str = Form(default='')):
    """Менять макеты может только тот, кто знает код команды."""
    team_code = os.environ.get('TEAM_CODE', '')
    if not team_code:
        raise HTTPException(403, 'Добавление закрыто: на сервере не задан TEAM_CODE')
    if code != team_code:
        raise HTTPException(403, 'Неверный код команды')


def find_screen(screen_id: str, db=Depends(get_db)):
    screen = db.get(Screen, screen_id)
    if screen is None:
        raise HTTPException(404, 'Макет не найден')
    return screen


def find_own_screen(screen=Depends(find_screen)):
    """Готовые макеты менять нельзя: по ним посчитан анализ."""
    if not screen.image.startswith('/static/uploads/'):
        raise HTTPException(409, 'Готовые макеты Mechaterra менять нельзя')
    return screen


def read_size(content, image_type):
    """Проверяет, что файл действительно картинка, и возвращает её размер."""
    try:
        height, width = imread(io.BytesIO(content), format=image_type).shape[:2]
    except Exception:       # у разных форматов разные исключения
        raise HTTPException(400, 'Не получилось прочитать картинку')
    return width, height


@router.get('', response_class=HTMLResponse)
def screens_page(request: Request, db=Depends(get_db)):
    screens = db.scalars(select(Screen).order_by(Screen.title, Screen.version)).all()
    return templates.TemplateResponse(request=request, name='screens.html', context={
        'screens': screens,
    })


@router.post('', dependencies=[Depends(check_code)])
def add_screen(
    title: str = Form(min_length=1, max_length=60),
    version: Literal['A', 'B'] = Form(),
    image: UploadFile = File(),
    db=Depends(get_db),
):
    title = title.strip()
    if not title:
        raise HTTPException(400, 'Напиши название экрана')
    if image.content_type not in IMAGE_TYPES:
        raise HTTPException(400, 'Нужна картинка PNG или JPG')
    content = image.file.read(MAX_SIZE + 1)
    if len(content) > MAX_SIZE:
        raise HTTPException(400, 'Картинка больше 5 МБ')

    # Версии A и B одного экрана связывает общее название.
    other = db.scalars(select(Screen).where(Screen.title == title)).all()
    if version in [screen.version for screen in other]:
        raise HTTPException(409, f'Экран «{title}» в версии {version} уже есть')

    image_type = IMAGE_TYPES[image.content_type]
    width, height = read_size(content, image_type)
    screen_id = secrets.token_hex(4)
    path = UPLOADS / f'{screen_id}.{image_type}'
    path.write_bytes(content)

    db.add(Screen(id=screen_id, name=other[0].name if other else title, title=title,
                  version=version, width=width, height=height, image=f'/{path.as_posix()}'))
    db.commit()
    return RedirectResponse(f'/screens/{screen_id}', status_code=303)


@router.get('/{screen_id}', response_class=HTMLResponse)
def screen_page(request: Request, screen=Depends(find_screen), db=Depends(get_db)):
    tasks = [task for task in get_tasks(db) if task.screen_name == screen.name]
    versions = db.scalars(select(Screen).where(Screen.name == screen.name)).all()
    return templates.TemplateResponse(request=request, name='screen.html', context={
        'screen': screen, 'tasks': tasks, 'versions': len(versions),
        'is_own': screen.image.startswith('/static/uploads/'),
    })


@router.post('/{screen_id}/elements', dependencies=[Depends(check_code)])
def add_element(
    title: str = Form(min_length=1, max_length=40),
    x1: int = Form(ge=0), y1: int = Form(ge=0), x2: int = Form(ge=0), y2: int = Form(ge=0),
    screen=Depends(find_own_screen), db=Depends(get_db),
):
    # Название служит ключом, по нему элемент узнают в другой версии экрана.
    title = title.replace('>', ' ').strip()
    if not title:
        raise HTTPException(400, 'Напиши название элемента')
    if screen.get_element(title) is not None:
        raise HTTPException(409, f'Элемент «{title}» уже есть')
    if x1 == x2 or y1 == y2:
        raise HTTPException(400, 'Отметь на макете два разных угла элемента')
    if max(x1, x2) > screen.width or max(y1, y2) > screen.height:
        raise HTTPException(400, 'Элемент выходит за край макета')

    screen.elements.append(Element(
        id=secrets.token_hex(4), key=title, title=title,
        x=min(x1, x2), y=min(y1, y2), w=abs(x1 - x2), h=abs(y1 - y2),
    ))
    db.commit()
    return RedirectResponse(f'/screens/{screen.id}', status_code=303)


@router.post('/{screen_id}/tasks', dependencies=[Depends(check_code)])
def add_task(
    text: str = Form(min_length=1, max_length=120),
    time_limit_s: int = Form(ge=10, le=300),
    step1: str = Form(), step2: str = Form(default=''), step3: str = Form(default=''),
    screen=Depends(find_own_screen), db=Depends(get_db),
):
    if not text.strip():
        raise HTTPException(400, 'Напиши текст задания')
    steps = [step for step in [step1, step2, step3] if step]
    for step in steps:
        if screen.get_element(step) is None:
            raise HTTPException(400, f'На макете нет элемента «{step}»')
    number = max(task.number for task in get_tasks(db)) + 1
    db.add(Task(id=f'T{number}', screen_name=screen.name, text=text.strip(),
                target_path=' > '.join(steps), time_limit_s=time_limit_s))
    db.commit()
    return RedirectResponse(f'/screens/{screen.id}', status_code=303)


@router.post('/{screen_id}/delete', dependencies=[Depends(check_code)])
def delete_screen(screen=Depends(find_own_screen), db=Depends(get_db)):
    """Удаляет макет вместе с прохождениями, а задания удаляет с последней версией."""
    for session in db.scalars(select(TestSession).where(TestSession.screen_id == screen.id)):
        db.delete(session)
    db.flush()

    versions = db.scalars(select(Screen).where(Screen.name == screen.name)).all()
    if len(versions) == 1:
        for task in db.scalars(select(Task).where(Task.screen_name == screen.name)):
            db.delete(task)
    path = Path(screen.image.lstrip('/'))
    db.delete(screen)
    db.commit()
    path.unlink(missing_ok=True)
    return RedirectResponse('/screens', status_code=303)
