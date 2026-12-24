from sqlalchemy import Column, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from .db_session import Base


class Screen(Base):
    """Макет экрана в одной из версий: A или B."""
    __tablename__ = 'screens'
    __table_args__ = (UniqueConstraint('name', 'version'),)

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)       # одинаковое у версий A и B
    title = Column(String, nullable=False)
    version = Column(String, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    image = Column(String, nullable=False)      # путь к картинке макета

    elements = relationship('Element', back_populates='screen', cascade='all, delete-orphan')

    def find_element(self, x, y):
        """Возвращает элемент под точкой или None, если клик мимо."""
        found = [element for element in self.elements if (x, y) in element]
        if not found:
            return None
        # Если элементы перекрываются, берём меньший: кнопка лежит поверх карточки.
        return min(found, key=lambda element: element.area)

    def get_element(self, key):
        for element in self.elements:
            if element.key == key:
                return element
        return None

    def supports(self, task):
        """Есть ли на экране все элементы, нужные для задания."""
        return all(self.get_element(key) is not None for key in task.steps)

    def __str__(self):
        return f'{self.title}, версия {self.version}'


class Element(Base):
    """Прямоугольная область на экране: кнопка, вкладка, блок."""
    __tablename__ = 'elements'
    __table_args__ = (UniqueConstraint('screen_id', 'key'),)

    id = Column(String, primary_key=True)
    screen_id = Column(String, ForeignKey('screens.id'), nullable=False)
    key = Column(String, nullable=False)        # одинаковый у версий A и B
    title = Column(String, nullable=False)
    x = Column(Integer, nullable=False)
    y = Column(Integer, nullable=False)
    w = Column(Integer, nullable=False)
    h = Column(Integer, nullable=False)

    screen = relationship('Screen', back_populates='elements')

    @property
    def area(self):
        return self.w * self.h

    def __contains__(self, point):
        """Позволяет писать: (x, y) in element."""
        x, y = point
        return self.x <= x <= self.x + self.w and self.y <= y <= self.y + self.h
