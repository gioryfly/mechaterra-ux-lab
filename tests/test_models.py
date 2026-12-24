import unittest

from app.models import Element, Screen, SusAnswer, Task, Tester, TestSession
from app.services.loader import read_csv


class TestScreen(unittest.TestCase):
    def setUp(self):
        self.card = Element(id='1', key='card', title='Карточка', x=0, y=0, w=200, h=200)
        self.button = Element(id='2', key='button', title='Кнопка', x=50, y=50, w=40, h=20)
        self.screen = Screen(title='Меню', version='A', elements=[self.card, self.button])

    def test_point_in_element(self):
        self.assertIn((60, 60), self.button)
        self.assertNotIn((10, 10), self.button)

    def test_border_belongs_to_element(self):
        self.assertIn((50, 50), self.button)
        self.assertIn((90, 70), self.button)

    def test_small_element_is_on_top(self):
        self.assertIs(self.screen.find_element(60, 60), self.button)

    def test_click_past_elements(self):
        self.assertIsNone(self.screen.find_element(500, 500))


class TestTestSession(unittest.TestCase):
    def setUp(self):
        screen = Screen(title='Редактор', version='A', elements=[
            Element(id='1', key='motor', title='Мотор', x=0, y=0, w=50, h=50),
            Element(id='2', key='frame', title='Рама', x=100, y=0, w=50, h=50),
        ])
        task = Task(text='Прикрепи мотор к раме', target_path='motor > frame', time_limit_s=60)
        self.session = TestSession(task=task, screen=screen, finished=False, errors=0)

    def test_right_path(self):
        self.assertTrue(self.session.add_click(10, 10, 1000))
        self.assertFalse(self.session.finished)
        self.assertTrue(self.session.add_click(110, 10, 2500))
        self.assertTrue(self.session.finished)
        self.assertEqual(self.session.success, 1)
        self.assertEqual(self.session.time_s, 2.5)

    def test_wrong_order_is_error(self):
        self.assertFalse(self.session.add_click(110, 10, 1000))
        self.assertEqual(self.session.errors, 1)
        self.assertEqual(self.session.step, 0)

    def test_time_is_over(self):
        self.session.add_click(10, 10, 61000)
        self.assertTrue(self.session.finished)
        self.assertEqual(self.session.success, 0)
        self.assertEqual(self.session.time_s, 60)

    def test_click_after_finish(self):
        self.session.finish(5000, success=False, gave_up=True)
        with self.assertRaises(ValueError):
            self.session.add_click(10, 10, 6000)


class TestSus(unittest.TestCase):
    def make_answer(self, good, bad):
        return SusAnswer(q1=good, q2=bad, q3=good, q4=bad, q5=good,
                         q6=bad, q7=good, q8=bad, q9=good, q10=bad)

    def test_best_score(self):
        self.assertEqual(self.make_answer(good=5, bad=1).score, 100)

    def test_worst_score(self):
        self.assertEqual(self.make_answer(good=1, bad=5).score, 0)

    def test_middle_score(self):
        self.assertEqual(self.make_answer(good=3, bad=3).score, 50)


class TestTester(unittest.TestCase):
    def test_group_by_age(self):
        self.assertEqual(Tester.group_by_age(17), 'школьник')
        self.assertEqual(Tester.group_by_age(18), 'взрослый')


class TestClicksFromCsv(unittest.TestCase):
    def test_find_element_matches_csv(self):
        """Сервис определяет элемент под кликом так же, как в готовых данных."""
        screens = {row['screen_id']: Screen() for row in read_csv('screens')}
        for row in read_csv('elements'):
            screens[row['screen_id']].elements.append(Element(
                id=row['element_id'], x=int(row['x']), y=int(row['y']),
                w=int(row['w']), h=int(row['h']),
            ))
        session_screen = {row['session_id']: row['screen_id'] for row in read_csv('sessions')}

        for row in read_csv('clicks'):
            screen = screens[session_screen[row['session_id']]]
            element = screen.find_element(int(row['x']), int(row['y']))
            self.assertEqual(element.id if element else '', row['element_id'])


if __name__ == '__main__':
    unittest.main()
