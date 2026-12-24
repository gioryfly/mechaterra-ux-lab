from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from .db_session import Base


class Tester(Base):
    """Участник теста. Имя не храним: для анализа оно не нужно."""
    __tablename__ = 'testers'

    id = Column(String, primary_key=True)
    group = Column(String, nullable=False)              # школьник или взрослый
    age = Column(Integer, nullable=False)
    coding_experience = Column(String, nullable=False)
    device = Column(String, nullable=False)
    version = Column(String, nullable=False)            # какую версию экранов видит
    source = Column(String, nullable=False)             # синтетика или сайт

    sessions = relationship('TestSession', back_populates='tester')
    sus = relationship('SusAnswer', back_populates='tester', uselist=False)

    @staticmethod
    def group_by_age(age):
        if age < 18:
            return 'школьник'
        return 'взрослый'
