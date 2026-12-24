"""Метрики удобства. У всех один интерфейс, поэтому страница не проверяет их тип."""


class Metric:
    """Базовый класс. Наследник задаёт название и способ расчёта."""
    title = ''
    unit = ''
    higher_is_better = True

    def calculate(self, results):
        raise NotImplementedError('Метрика должна определить метод calculate')

    def compare(self, results):
        """Считает метрику для версий A и B и определяет, какая лучше."""
        a = self.calculate(results.filter(version='A'))
        b = self.calculate(results.filter(version='B'))
        return {
            'title': self.title,
            'a': self.format(a),
            'b': self.format(b),
            'winner': self.get_winner(a, b),
        }

    def get_winner(self, a, b):
        if a is None or b is None or a == b:
            return ''
        if (b > a) == self.higher_is_better:
            return 'B'
        return 'A'

    def format(self, value):
        if value is None:
            return 'нет данных'
        return f'{value:.1f}'.replace('.', ',') + self.unit


class SuccessMetric(Metric):
    title = 'Выполнили задание'
    unit = '%'

    def calculate(self, results):
        if len(results) == 0:
            return None
        return results.sessions['success'].mean() * 100


class TimeMetric(Metric):
    title = 'Время на задание, медиана'
    unit = ' с'
    higher_is_better = False

    def calculate(self, results):
        if len(results) == 0:
            return None
        return results.sessions['time_s'].median()


class ErrorsMetric(Metric):
    title = 'Ошибок за задание'
    higher_is_better = False

    def calculate(self, results):
        if len(results) == 0:
            return None
        return results.sessions['errors'].mean()


class GaveUpMetric(Metric):
    title = 'Сдались'
    unit = '%'
    higher_is_better = False

    def calculate(self, results):
        if len(results) == 0:
            return None
        return results.sessions['gave_up'].mean() * 100


class SusMetric(Metric):
    title = 'Оценка удобства SUS, из 100'

    def calculate(self, results):
        if len(results.sus) == 0:
            return None
        return results.sus['score'].mean()


ALL_METRICS = [SuccessMetric(), TimeMetric(), ErrorsMetric(), GaveUpMetric(), SusMetric()]
