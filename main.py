import uvicorn
from fastapi import FastAPI
from fastapi.exception_handlers import http_exception_handler
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.depends import templates
from app.api.pages import router as pages_router
from app.api.results import router as results_router
from app.api.screens import router as screens_router
from app.api.testing import router as testing_router
from app.services.loader import create_database

create_database()

app = FastAPI(title='Mechaterra UX Lab')
app.mount('/static', StaticFiles(directory='static'), name='static')
app.include_router(pages_router)
app.include_router(testing_router)
app.include_router(results_router)
app.include_router(screens_router)


@app.exception_handler(StarletteHTTPException)
async def handle_error(request, exc):
    """Для API ошибка остаётся в JSON, для страниц показываем HTML."""
    if request.url.path.startswith('/api'):
        return await http_exception_handler(request, exc)
    return templates.TemplateResponse(
        request=request, name='error.html', status_code=exc.status_code,
        context={'code': exc.status_code, 'detail': exc.detail},
    )


if __name__ == '__main__':
    uvicorn.run(app, host='127.0.0.1', port=8080)
