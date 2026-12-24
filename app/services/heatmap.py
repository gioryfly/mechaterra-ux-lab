"""Тепловая карта кликов."""
from pathlib import Path

import numpy as np
from matplotlib.image import imread
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent.parent


class HeatmapBuilder:
    """Считает клики по клеткам экрана и рисует их поверх макета."""
    ROWS = 18
    COLUMNS = 32

    def __init__(self, screen, clicks):
        self.screen = screen
        # Скрытое поле: снаружи карту получают через методы.
        self.__heat = self.__count(clicks)

    def __count(self, clicks):
        heat, _, _ = np.histogram2d(
            [click.y for click in clicks],
            [click.x for click in clicks],
            bins=[self.ROWS, self.COLUMNS],
            range=[[0, self.screen.height], [0, self.screen.width]],
        )
        return heat

    def get_max(self):
        """Клики в самой горячей клетке. Нужны для общей шкалы двух версий."""
        return int(self.__heat.max())

    def get_total(self):
        return int(self.__heat.sum())

    def draw(self, ax, max_clicks):
        width, height = self.screen.width, self.screen.height
        path = ROOT / self.screen.image.lstrip('/')
        if path.exists():
            ax.imshow(imread(path), extent=[0, width, height, 0])

        # Пустые клетки прозрачные, а чем больше кликов, тем клетка плотнее.
        max_clicks = max(max_clicks, 1)
        alpha = np.where(self.__heat == 0, 0, 0.3 + 0.6 * self.__heat / max_clicks)
        image = ax.imshow(self.__heat, extent=[0, width, height, 0], cmap='autumn_r',
                          alpha=alpha, vmin=0, vmax=max_clicks)

        for element in self.screen.elements:
            ax.add_patch(Rectangle((element.x, element.y), element.w, element.h,
                                   fill=False, edgecolor='white', lw=0.8))
        ax.set_xlim(0, width)
        ax.set_ylim(height, 0)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f'Версия {self.screen.version}: {self.get_total()} кликов')
        return image
