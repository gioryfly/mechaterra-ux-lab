from sqlalchemy import Column, Integer, String

from .db_session import Base


class Task(Base):
    """Задание для тестера и правильный путь кликов."""
    __tablename__ = 'tasks'

    id = Column(String, primary_key=True)
    screen_name = Column(String, nullable=False)
    text = Column(String, nullable=False)
    target_path = Column(String, nullable=False)    # например: tab_parts > btn_motor > frame
    time_limit_s = Column(Integer, nullable=False, default=60)

    @property
    def steps(self):
        """Путь кликов списком: ['tab_parts', 'btn_motor', 'frame']."""
        return self.target_path.split(' > ')

    @property
    def number(self):
        """Номер задания: у T12 это 12. Нужен, чтобы T10 шло после T9."""
        return int(self.id[1:])

    def __len__(self):
        return len(self.steps)

    def __str__(self):
        return self.text
