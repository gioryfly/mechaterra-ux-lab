"""Тесты работают со своей временной базой, а не с рабочей."""
import os
import tempfile

from app.models import Session
from app.models.db_session import make_engine

FOLDER = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
Session.configure(bind=make_engine(os.path.join(FOLDER.name, 'test.db')))
os.environ['TEAM_CODE'] = 'test-code'
