# tasks/tests.py
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from .models import Task

class TaskViewsTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        self.user1 = User.objects.create_user(username='user1', password='pass123')
        self.user2 = User.objects.create_user(username='user2', password='pass123')
        
        # Создаем 6 задач для user1 (чтобы проверить пагинацию)
        for i in range(6):
            Task.objects.create(owner=self.user1, title=f'Task {i}', status='todo')
            
        # Создаем 1 задачу для user2
        self.user2_task = Task.objects.create(owner=self.user2, title='User2 Task', status='todo')

    def test_redirect_when_not_logged_in(self):
        """1. Перенаправление на страницу входа, если не авторизован"""
        response = self.client.get(reverse('tasks:list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_list_isolation(self):
        """2. Изоляция списка: пользователь видит только свои задачи"""
        self.client.login(username='user1', password='pass123')
        response = self.client.get(reverse('tasks:list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tasks']), 5) #paginate_by = 5, всего 6
        for task in response.context['tasks']:
            self.assertEqual(task.owner, self.user1)

    def test_pagination(self):
        """3. Пагинация работает корректно"""
        self.client.login(username='user1', password='pass123')
        response = self.client.get(reverse('tasks:list') + '?page=2')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['tasks']), 1) # 6 задач, на 2 странице 1 задача

    def test_create_task(self):
        """4. Создание задачи через форму"""
        self.client.login(username='user1', password='pass123')
        response = self.client.post(reverse('tasks:create'), {
            'title': 'New Task',
            'description': 'Desc',
            'status': 'todo'
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Task.objects.filter(title='New Task', owner=self.user1).exists())

    def test_form_validation(self):
        """5. Валидация формы: пустое название отклоняется"""
        self.client.login(username='user1', password='pass123')
        response = self.client.post(reverse('tasks:create'), {
            'title': '   ', # Только пробелы
            'description': 'Desc',
            'status': 'todo'
        })
        self.assertEqual(response.status_code, 200) # Остается на форме
        self.assertFormError(response.context['form'], 'title', 'Название не может быть пустым или состоять только из пробелов.')

    def test_forbidden_access_to_others_task(self):
        """6. Запрет доступа к чужой задаче (404)"""
        self.client.login(username='user1', password='pass123')
        # Пытаемся открыть задачу user2
        response = self.client.get(reverse('tasks:detail', kwargs={'pk': self.user2_task.pk}))
        self.assertEqual(response.status_code, 404)