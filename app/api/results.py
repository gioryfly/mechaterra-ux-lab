"""Страница результатов: метрики, графики, тепловые карты."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select

from app.api.depends import get_db, templates
from app.models import ClickEvent, Screen, Task, Tester, TestSession
from app.services.charts import draw_heatmaps, draw_success_chart
from app.services.heatmap import HeatmapBuilder
from app.services.metrics import ALL_METRICS
from app.services.results import Results

router = APIRouter(prefix='/results', tags=['Результаты'])

Group = Literal['школьник', 'взрослый']
Source = Literal['синтетика', 'сайт']


@router.get('', response_class=HTMLResponse)
def results_page(request: Request, group: Group = 'школьник', source: Source = 'синтетика',
                 task_id: str = 'T1', db=Depends(get_db)):
    results = Results.from_db(db).filter(group=group, source=source)
    tasks = db.scalars(select(Task).order_by(Task.id)).all()
    return templates.TemplateResponse(request=request, name='results.html', context={
        'rows': [metric.compare(results) for metric in ALL_METRICS],
        'interval': results.success_interval(),
        'sessions': len(results), 'testers': results.count_testers(),
        'tasks': tasks, 'group': group, 'source': source, 'task_id': task_id,
    })


@router.get('/success.png')
def success_chart(group: Group = 'школьник', source: Source = 'синтетика', db=Depends(get_db)):
    results = Results.from_db(db).filter(group=group, source=source)
    tasks = db.scalars(select(Task).order_by(Task.id)).all()
    return Response(draw_success_chart(results, tasks), media_type='image/png')


@router.get('/heatmap.png')
def heatmap(task_id: str, group: Group = 'школьник', source: Source = 'синтетика',
            db=Depends(get_db)):
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(404, 'Задание не найдено')

    builders = []
    screens = select(Screen).where(Screen.name == task.screen_name).order_by(Screen.version)
    for screen in db.scalars(screens):
        clicks = db.scalars(
            select(ClickEvent).join(TestSession).join(Tester).where(
                TestSession.task_id == task.id, TestSession.screen_id == screen.id,
                TestSession.finished, Tester.group == group, Tester.source == source,
            )
        ).all()
        builders.append(HeatmapBuilder(screen, clicks))
    if not builders:
        raise HTTPException(404, 'Для задания нет экранов')
    return Response(draw_heatmaps(builders), media_type='image/png')
