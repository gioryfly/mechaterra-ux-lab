import io
import unittest

import numpy as np
from fastapi.testclient import TestClient
from matplotlib.image import imsave

from main import app


def make_picture():
    buffer = io.BytesIO()
    imsave(buffer, np.zeros((100, 200, 3)), format='png')
    return buffer.getvalue()


class TestSite(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def start_test(self):
        response = self.client.post('/test', data={
            'age': 13, 'coding_experience': 'Scratch', 'device': 'компьютер',
        })
        self.assertEqual(response.status_code, 200)
        return response.url.path.split('/')[2]

    def start_task(self, tester_id, task_id):
        response = self.client.post('/api/sessions', json={'tester_id': tester_id, 'task_id': task_id})
        self.assertEqual(response.status_code, 201)
        return f"/api/sessions/{response.json()['id']}"

    def test_pages_open(self):
        for url in ['/', '/test', '/results', '/screens', '/screens/S1', '/ping']:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_charts_are_png(self):
        for url in ['/results/success.png', '/results/heatmap.png?task_id=T1']:
            response = self.client.get(url)
            self.assertEqual(response.headers['Content-Type'], 'image/png')

    def test_page_not_found(self):
        response = self.client.get('/missing')
        self.assertEqual(response.status_code, 404)
        self.assertIn('Такой страницы нет', response.text)

    def test_synthetic_tester_is_closed(self):
        self.assertEqual(self.client.get('/test/P001').status_code, 404)

    def test_correct_click_finishes_task(self):
        url = self.start_task(self.start_test(), 'T4')
        wrong = self.client.post(f'{url}/clicks', json={'x': 5, 'y': 700, 't_ms': 500}).json()
        self.assertFalse(wrong['is_correct'])
        # здесь кнопка есть и в A, и в B
        right = self.client.post(f'{url}/clicks', json={'x': 1210, 'y': 50, 't_ms': 900}).json()
        self.assertTrue(right['finished'])
        self.assertTrue(right['success'])

    def test_early_click_and_hint(self):
        url = self.start_task(self.start_test(), 'T5')
        click = self.client.post(f'{url}/clicks', json={'x': 210, 'y': 270, 't_ms': 500}).json()
        self.assertFalse(click['is_correct'])
        self.assertTrue(click['is_early'])
        self.assertIsNone(click['box'])
        self.assertEqual(self.client.post(f'{url}/hint').json()['title'], 'Играть')

    def test_click_after_finish(self):
        url = self.start_task(self.start_test(), 'T1')
        self.client.post(f'{url}/finish', json={'t_ms': 3000, 'gave_up': True})
        response = self.client.post(f'{url}/clicks', json={'x': 1, 'y': 1, 't_ms': 4000})
        self.assertEqual(response.status_code, 409)

    def test_wrong_age(self):
        response = self.client.post('/test', data={
            'age': 3, 'coding_experience': 'нет', 'device': 'телефон',
        })
        self.assertEqual(response.status_code, 422)

    def test_sus_can_be_sent_once(self):
        tester_id = self.start_test()
        answers = {f'q{i}': 3 for i in range(1, 11)}
        response = self.client.post(f'/test/{tester_id}/sus', data=answers)
        self.assertIn('50 из 100', response.text)
        self.assertEqual(self.client.post(f'/test/{tester_id}/sus', data=answers).status_code, 409)


class TestScreens(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def add_screen(self, code='test-code', content=None):
        return self.client.post(
            '/screens', data={'title': 'Магазин', 'version': 'A', 'code': code},
            files={'image': ('shop.png', content or make_picture(), 'image/png')},
        )

    def test_wrong_code(self):
        self.assertEqual(self.add_screen(code='no').status_code, 403)

    def test_not_a_picture(self):
        self.assertEqual(self.add_screen(content=b'text').status_code, 400)

    def test_ready_screen_is_protected(self):
        response = self.client.post('/screens/S1/delete', data={'code': 'test-code'})
        self.assertEqual(response.status_code, 409)

    def test_add_and_delete_screen(self):
        response = self.add_screen()
        self.assertEqual(response.status_code, 200)
        url = response.url.path
        self.assertEqual(self.add_screen().status_code, 409)

        response = self.client.post(f'{url}/elements', data={
            'title': 'Купить', 'x1': 90, 'y1': 60, 'x2': 10, 'y2': 20, 'code': 'test-code',
        })
        self.assertIn('Купить', response.text)
        response = self.client.post(f'{url}/tasks', data={
            'text': 'Купи колесо', 'step1': 'Купить', 'time_limit_s': 30, 'code': 'test-code',
        })
        self.assertIn('Купи колесо', response.text)

        self.client.post(f'{url}/delete', data={'code': 'test-code'})
        self.assertEqual(self.client.get(url).status_code, 404)


if __name__ == '__main__':
    unittest.main()
