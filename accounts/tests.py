from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Course, Department


class RegistryApiTests(TestCase):
    def setUp(self):
        users = get_user_model()
        self.student = users.objects.create_user(username='student')
        self.methodist = users.objects.create_user(username='methodist')
        self.methodist.groups.add(Group.objects.create(name='Методист'))
        self.client = APIClient()
        self.client.force_login(self.methodist)

    def test_related_crud_and_department_protection(self):
        faculty = self.client.post('/api/departments/', {'name': 'Информатика'}, format='json')
        self.assertEqual(faculty.status_code, 201)
        faculty_url = f'/api/departments/{faculty.data["id"]}/'
        self.assertEqual(self.client.get(faculty_url).data['course_count'], 0)
        self.assertEqual(self.client.put(faculty_url, {'name': 'Вычислительные системы'}, format='json').status_code, 200)
        course = self.client.post('/api/courses/', {
            'title': 'Python', 'department': faculty.data['id'],
        }, format='json')
        self.assertEqual(course.status_code, 201)
        self.assertEqual(course.data['department_name'], 'Вычислительные системы')
        url = f'/api/courses/{course.data["id"]}/'
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.patch(url, {'description': 'Практикум'}, format='json').status_code, 200)
        self.assertEqual(Course.objects.get(pk=course.data['id']).description, 'Практикум')
        self.assertEqual(self.client.delete(faculty_url).status_code, 409)
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.delete(faculty_url).status_code, 204)

    def test_filters_are_combined_and_relationship_is_validated(self):
        first = Department.objects.create(name='A')
        second = Department.objects.create(name='B')
        Course.objects.create(title='Python A', department=first)
        Course.objects.create(title='Python B', department=first)
        Course.objects.create(title='Python C', department=second)
        Course.objects.create(title='SQL', department=first)
        response = self.client.get('/api/courses/', {
            'search': 'Python', 'department': first.pk, 'ordering': '-title', 'description': 'empty',
        })
        self.assertEqual([c['title'] for c in response.data['results']], ['Python B', 'Python A'])
        self.assertEqual(self.client.post('/api/courses/', {}, format='json').status_code, 400)
        invalid = self.client.post('/api/courses/', {'title': 'Неверная связь', 'department': 999999}, format='json')
        self.assertEqual(invalid.status_code, 400)
        self.assertIn('department', invalid.data)

    def test_session_role_and_csrf(self):
        department = Department.objects.create(name='A')
        self.client.force_login(self.student)
        self.assertEqual(self.client.get('/api/departments/').status_code, 200)
        self.assertEqual(self.client.delete(f'/api/departments/{department.pk}/').status_code, 403)
        self.assertEqual(self.client.post('/api/courses/', {}, format='json').status_code, 403)
        strict_client = APIClient(enforce_csrf_checks=True)
        strict_client.force_login(self.methodist)
        self.assertEqual(strict_client.post('/api/departments/', {'name': 'B'}, format='json').status_code, 403)
        strict_client.get('/workspace/')
        csrf = strict_client.cookies['csrftoken'].value
        response = strict_client.post('/api/departments/', {'name': 'B'}, format='json', HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 201)
