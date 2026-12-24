from sqlalchemy import Boolean, Column, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .db_session import Base


class TestSession(Base):
    """Прохождение одного задания одним тестером."""
    __tablename__ = 'sessions'
    __test__ = False    # это модель, а не класс с тестами

    id = Column(String, primary_key=True)
    tester_id = Column(String, ForeignKey('testers.id'), nullable=False)
    task_id = Column(String, ForeignKey('tasks.id'), nullable=False)
    screen_id = Column(String, ForeignKey('screens.id'), nullable=False)
    date = Column(String, nullable=False)
    finished = Column(Boolean, nullable=False, default=False)
    success = Column(Integer, nullable=False, default=0)
    time_s = Column(Float, nullable=False, default=0)
    errors = Column(Integer, nullable=False, default=0)
    gave_up = Column(Integer, nullable=False, default=0)
    hints_used = Column(Integer, nullable=False, default=0)

    tester = relationship('Tester', back_populates='sessions')
    task = relationship('Task')
    screen = relationship('Screen')
    clicks = relationship('ClickEvent', back_populates='session',
                          order_by='ClickEvent.click_no', cascade='all, delete-orphan')

    @property
    def step(self):
        """Сколько шагов задания уже выполнено."""
        return len([click for click in self.clicks if click.is_correct])

    def add_click(self, x, y, t_ms):
        """Записывает клик и проверяет, попал ли он в нужный элемент."""
        if self.finished:
            raise ValueError('Задание уже завершено')

        if t_ms > self.task.time_limit_s * 1000:
            self.finish(t_ms, success=False)
            return False

        element = self.screen.find_element(x, y)
        is_correct = element is not None and element.key == self.task.steps[self.step]
        self.clicks.append(ClickEvent(
            click_no=len(self.clicks) + 1,
            t_ms=t_ms,
            x=x,
            y=y,
            element_id=element.id if element else None,
            is_correct=int(is_correct),
        ))

        if not is_correct:
            self.errors += 1
        elif self.step == len(self.task):
            self.finish(t_ms, success=True)
        return is_correct

    def finish(self, t_ms, success, gave_up=False):
        if self.finished:
            raise ValueError('Задание уже завершено')
        self.finished = True
        self.success = int(success)
        self.gave_up = int(gave_up)
        self.time_s = round(min(t_ms / 1000, self.task.time_limit_s), 1)

    def get_hint(self):
        """Подсказывает следующий элемент и запоминает, что подсказка была."""
        self.hints_used = 1
        element = self.screen.get_element(self.task.steps[self.step])
        return f'Ищи элемент: {element.title}'


class ClickEvent(Base):
    """Один клик по макету."""
    __tablename__ = 'clicks'

    id = Column(Integer, primary_key=True)
    session_id = Column(String, ForeignKey('sessions.id'), nullable=False)
    click_no = Column(Integer, nullable=False)
    t_ms = Column(Integer, nullable=False)
    x = Column(Integer, nullable=False)
    y = Column(Integer, nullable=False)
    element_id = Column(String, ForeignKey('elements.id'))   # None, если клик мимо
    is_correct = Column(Integer, nullable=False)

    session = relationship('TestSession', back_populates='clicks')
