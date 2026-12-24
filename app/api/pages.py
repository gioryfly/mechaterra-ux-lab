from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse

from app.api.depends import get_db, templates
from app.services.metrics import SuccessMetric
from app.services.results import Results

router = APIRouter()


@router.get('/', response_class=HTMLResponse)
def index(request: Request, db=Depends(get_db)):
    results = Results.from_db(db).filter(version='A', source='синтетика')
    metric = SuccessMetric()
    return templates.TemplateResponse(request=request, name='index.html', context={
        'adults': round(metric.calculate(results.filter(group='взрослый'))),
        'kids': round(metric.calculate(results.filter(group='школьник'))),
    })


@router.get('/ping')
def ping():
    return {'status': 'ok'}
