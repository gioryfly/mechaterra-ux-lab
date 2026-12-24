"""Графики для сайта. Возвращают готовую картинку PNG."""
import io

import numpy as np
# На сайте несколько запросов идут одновременно, а plt хранит один общий график.
# Поэтому создаём отдельный Figure для каждой картинки.
from matplotlib.figure import Figure

COLORS = {'A': '#c9772b', 'B': '#2f7f73'}


def figure_to_png(fig):
    buffer = io.BytesIO()       # «файл» в памяти вместо файла на диске
    fig.savefig(buffer, format='png', dpi=130)
    return buffer.getvalue()


def draw_success_chart(results, tasks):
    """Доля выполненных заданий в версиях A и B."""
    fig = Figure(figsize=(9, 4), layout='constrained')
    ax = fig.subplots()
    x = np.arange(len(tasks))

    for version, shift in [('A', -0.2), ('B', 0.2)]:
        success = results.filter(version=version).sessions.groupby('task_id')['success'].mean() * 100
        # NaN вместо нуля: «никто не проходил» и «никто не справился» это разное.
        values = [success.get(task.id, np.nan) for task in tasks]
        bars = ax.bar(x + shift, values, width=0.38, label=f'Версия {version}', color=COLORS[version])
        ax.bar_label(bars, labels=['' if np.isnan(v) else f'{v:.0f}' for v in values], fontsize=9)

    ax.set_xticks(x, [task.id for task in tasks])
    ax.set_ylim(0, 120)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel('Выполнили задание, %')
    ax.legend(ncol=2, loc='upper left', frameon=False)
    ax.spines[['top', 'right']].set_visible(False)
    return figure_to_png(fig)


def draw_heatmaps(builders):
    """Тепловые карты версий рядом, с общей шкалой цвета."""
    fig = Figure(figsize=(7 * len(builders), 4.3), layout='constrained')
    axes = fig.subplots(1, len(builders), squeeze=False)[0]
    max_clicks = max(builder.get_max() for builder in builders)
    for ax, builder in zip(axes, builders):
        image = builder.draw(ax, max_clicks)
    fig.colorbar(image, ax=axes, label='Кликов в клетке')
    return figure_to_png(fig)
