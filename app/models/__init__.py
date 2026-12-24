# Импортируем все модели, чтобы SQLAlchemy знал о каждой таблице.
from .db_session import Base, Session, engine
from .screen import Element, Screen
from .task import Task
from .tester import Tester
from .test_session import ClickEvent, TestSession
from .sus import SusAnswer
