from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from .db_session import Base


class SusAnswer(Base):
    """Ответы одного тестера на анкету SUS: 10 вопросов, шкала от 1 до 5."""
    __tablename__ = 'sus'

    tester_id = Column(String, ForeignKey('testers.id'), primary_key=True)
    q1 = Column(Integer, nullable=False)
    q2 = Column(Integer, nullable=False)
    q3 = Column(Integer, nullable=False)
    q4 = Column(Integer, nullable=False)
    q5 = Column(Integer, nullable=False)
    q6 = Column(Integer, nullable=False)
    q7 = Column(Integer, nullable=False)
    q8 = Column(Integer, nullable=False)
    q9 = Column(Integer, nullable=False)
    q10 = Column(Integer, nullable=False)

    tester = relationship('Tester', back_populates='sus')

    @property
    def score(self):
        """Оценка от 0 до 100. Нечётные вопросы хвалят интерфейс, чётные ругают."""
        good = [self.q1, self.q3, self.q5, self.q7, self.q9]
        bad = [self.q2, self.q4, self.q6, self.q8, self.q10]
        points = sum(answer - 1 for answer in good) + sum(5 - answer for answer in bad)
        return points * 2.5
