import unittest

import pandas as pd

from app.models import ClickEvent, Screen
from app.services.heatmap import HeatmapBuilder
from app.services.metrics import (ALL_METRICS, ErrorsMetric, Metric, SuccessMetric,
                                  SusMetric, TimeMetric)
from app.services.results import Results


class TestMetrics(unittest.TestCase):
    def setUp(self):
        sessions = pd.DataFrame({
            'tester_id': ['1', '1', '2', '2'],
            'version': ['A', 'A', 'B', 'B'],
            'success': [1, 0, 1, 1],
            'time_s': [10.0, 30.0, 5.0, 7.0],
            'errors': [2, 4, 0, 1],
            'gave_up': [0, 1, 0, 0],
        })
        sus = pd.DataFrame({'version': ['A', 'B'], 'score': [50.0, 80.0]})
        self.results = Results(sessions, sus)

    def test_success(self):
        row = SuccessMetric().compare(self.results)
        self.assertEqual(row['a'], '50,0%')
        self.assertEqual(row['b'], '100,0%')
        self.assertEqual(row['winner'], 'B')

    def test_less_time_is_better(self):
        self.assertEqual(TimeMetric().compare(self.results)['winner'], 'B')

    def test_errors(self):
        self.assertEqual(ErrorsMetric().calculate(self.results), 1.75)

    def test_sus(self):
        self.assertEqual(SusMetric().calculate(self.results), 65)

    def test_no_data(self):
        empty = self.results.filter(version='C')
        for metric in ALL_METRICS:
            self.assertEqual(metric.compare(empty)['a'], 'нет данных')

    def test_base_metric_is_abstract(self):
        with self.assertRaises(NotImplementedError):
            Metric().calculate(self.results)

    def test_interval_needs_enough_testers(self):
        self.assertIsNone(self.results.success_interval())


class TestHeatmap(unittest.TestCase):
    def setUp(self):
        self.screen = Screen(width=1280, height=720, version='A')

    def test_counts_clicks(self):
        clicks = [ClickEvent(x=10, y=10), ClickEvent(x=15, y=12), ClickEvent(x=900, y=600)]
        heatmap = HeatmapBuilder(self.screen, clicks)
        self.assertEqual(heatmap.get_total(), 3)
        self.assertEqual(heatmap.get_max(), 2)

    def test_empty_heatmap(self):
        self.assertEqual(HeatmapBuilder(self.screen, []).get_max(), 0)


if __name__ == '__main__':
    unittest.main()
