from sqlalchemy import Column, Integer, String

from .db_session import Base


class Task(Base):
    __tablename__ = 'tasks'

    id = Column(String, primary_key=True)
    screen_name = Column(String, nullable=False)
    text = Column(String, nullable=False)
    target_path = Column(String, nullable=False)    # tab_parts > btn_motor > frame
    time_limit_s = Column(Integer, nullable=False, default=60)

    @property
    def steps(self):
        return self.target_path.split(' > ')

    @property
    def number(self):
        # T12 -> 12
        return int(self.id[1:])

    def __len__(self):
        return len(self.steps)

    def __str__(self):
        return self.text
