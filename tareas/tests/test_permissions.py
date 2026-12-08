from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from tareas.models import Tarea


class TaskAuthorizationTests(TestCase):
    def test_non_staff_cannot_access_admin_tasks(self):
        """CP-01: Un usuario autenticado sin privilegios (is_staff=False) recibe HTTP 403."""
        # Arrange
        User = get_user_model()
        user = User.objects.create_user(
            username='student_test',
            email='student_test@correo.com',
            password='SecurePass123!',
            is_staff=False,
        )

        # Act
        self.client.force_login(user)
        response = self.client.get(reverse('admin_task_list'))

        # Assert
        self.assertEqual(response.status_code, 403)

    def test_staff_can_access_admin_tasks(self):
        """CP-02: Un usuario administrador (is_staff=True) recibe HTTP 200 y visualiza los datos de las tareas."""
        # Arrange
        User = get_user_model()
        owner = User.objects.create_user(
            username='student_owner',
            email='student_owner@correo.com',
            password='SecurePass123!',
            is_staff=False,
        )
        admin_user = User.objects.create_user(
            username='admin_test',
            email='admin_test@correo.com',
            password='AdminPass123!',
            is_staff=True,
        )
        Tarea.objects.create(
            usuario=owner,
            nombre='Auditar módulo de permisos',
            descripcion='Revisar control de acceso por rol is_staff.',
            fecha_inicio=date(2026, 12, 8),
            fecha_fin=date(2026, 12, 10),
            estado=Tarea.ESTADO_EN_PROGRESO,
        )

        # Act
        self.client.force_login(admin_user)
        response = self.client.get(reverse('admin_task_list'))

        # Assert
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Listado administrativo de tareas')
        self.assertContains(response, 'Auditar módulo de permisos')
        self.assertContains(response, 'student_owner@correo.com')
