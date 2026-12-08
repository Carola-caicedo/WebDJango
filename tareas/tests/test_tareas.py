from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from tareas.forms import TareaForm
from tareas.models import Tarea
from tareas.task_rules import son_fechas_validas, tarea_en_fecha

User = get_user_model()


# ==========================================================
# HU-03 (SPRINT 3): GESTIONAR TAREAS Y CALENDARIO
# ==========================================================
class TestGestionarTareas(TestCase):

    def setUp(self):
        self.usuario = User.objects.create_user(
            username='usuario@correo.com',
            email='usuario@correo.com',
            first_name='Ana',
            password='Password123',
        )
        self.otro_usuario = User.objects.create_user(
            username='otro@correo.com',
            email='otro@correo.com',
            first_name='Luis',
            password='Password123',
        )

    def test_unidad_negocio_validacion_fechas_y_rango(self):
        """Prueba pura de lógica de negocio para validación de fechas y pertenencia al rango."""
        inicio = date(2026, 12, 10)
        fin_valido = date(2026, 12, 12)
        fin_invalido = date(2026, 12, 9)

        self.assertTrue(son_fechas_validas(inicio, inicio))       # mismo día es válido
        self.assertTrue(son_fechas_validas(inicio, fin_valido))   # fin posterior es válido
        self.assertFalse(son_fechas_validas(inicio, fin_invalido)) # fin anterior es inválido

        self.assertTrue(tarea_en_fecha(inicio, fin_valido, date(2026, 12, 11)))
        self.assertFalse(tarea_en_fecha(inicio, fin_valido, date(2026, 12, 13)))

    def test_ca_01_usuario_autenticado_crea_tarea_con_cinco_campos(self):
        """CA-01: Un usuario autenticado puede crear una tarea con los cinco campos definidos."""
        self.client.login(username='usuario@correo.com', password='Password123')

        datos = {
            'nombre': 'Entregar Sprint 3',
            'descripcion': 'Implementar CRUD de tareas y vista de calendario.',
            'fecha_inicio': '2026-12-01',
            'fecha_fin': '2026-12-05',
            'estado': Tarea.ESTADO_EN_PROGRESO,
        }
        respuesta = self.client.post(reverse('tarea_crear'), datos)
        self.assertRedirects(respuesta, reverse('tarea_lista'))

        tarea = Tarea.objects.get(nombre='Entregar Sprint 3')
        self.assertEqual(tarea.usuario, self.usuario)
        self.assertEqual(tarea.descripcion, 'Implementar CRUD de tareas y vista de calendario.')
        self.assertEqual(tarea.fecha_inicio, date(2026, 12, 1))
        self.assertEqual(tarea.fecha_fin, date(2026, 12, 5))
        self.assertEqual(tarea.estado, Tarea.ESTADO_EN_PROGRESO)

    def test_ca_02_valida_campos_obligatorios_y_rechaza_fechas_inconsistentes(self):
        """CA-02: Valida campos obligatorios y rechaza fecha_fin anterior a fecha_inicio."""
        # Campos obligatorios vacíos
        form_vacio = TareaForm(data={})
        self.assertFalse(form_vacio.is_valid())
        for campo in ('nombre', 'descripcion', 'fecha_inicio', 'fecha_fin', 'estado'):
            self.assertIn(campo, form_vacio.errors)

        # Fechas inconsistentes (fin anterior al inicio)
        form_fechas_mal = TareaForm(data={
            'nombre': 'Tarea con error',
            'descripcion': 'Descripción de prueba',
            'fecha_inicio': '2026-12-10',
            'fecha_fin': '2026-12-05',
            'estado': Tarea.ESTADO_PENDIENTE,
        })
        self.assertFalse(form_fechas_mal.is_valid())
        self.assertIn('fecha_fin', form_fechas_mal.errors)

    def test_ca_03_tarea_aparece_en_listado_y_calendario_en_su_rango(self):
        """CA-03: Una tarea guardada aparece en el listado y en el calendario dentro de su rango."""
        tarea = Tarea.objects.create(
            usuario=self.usuario,
            nombre='Preparar presentación',
            descripcion='Hacer diapositivas del proyecto.',
            fecha_inicio=date(2026, 12, 10),
            fecha_fin=date(2026, 12, 12),
            estado=Tarea.ESTADO_PENDIENTE,
        )
        self.client.login(username='usuario@correo.com', password='Password123')

        # 1. Aparece en el listado
        res_lista = self.client.get(reverse('tarea_lista'))
        self.assertEqual(res_lista.status_code, 200)
        self.assertContains(res_lista, 'Preparar presentación')

        # 2. Aparece en el calendario exactamente en los días 10, 11 y 12 de diciembre
        res_cal = self.client.get(reverse('tarea_calendario'), {'anio': 2026, 'mes': 12})
        self.assertEqual(res_cal.status_code, 200)
        self.assertContains(res_cal, 'Preparar presentación')

        fechas_con_tarea = [
            celda['fecha']
            for semana in res_cal.context['semanas']
            for celda in semana
            if tarea in celda['tareas']
        ]
        self.assertEqual(
            fechas_con_tarea,
            [date(2026, 12, 10), date(2026, 12, 11), date(2026, 12, 12)],
        )

    def test_ca_04_usuario_consulta_datos_completos_de_tarea(self):
        """CA-04: El usuario puede consultar los datos completos de una tarea."""
        tarea = Tarea.objects.create(
            usuario=self.usuario,
            nombre='Revisar documentación',
            descripcion='Verificar todos los criterios de aceptación del Sprint 3.',
            fecha_inicio=date(2026, 12, 3),
            fecha_fin=date(2026, 12, 6),
            estado=Tarea.ESTADO_COMPLETADA,
        )
        self.client.login(username='usuario@correo.com', password='Password123')

        res = self.client.get(reverse('tarea_detalle', kwargs={'pk': tarea.pk}))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Revisar documentación')
        self.assertContains(res, 'Verificar todos los criterios de aceptación del Sprint 3.')
        self.assertContains(res, '03/12/2026')
        self.assertContains(res, '06/12/2026')
        self.assertContains(res, 'Completada')

    def test_editar_y_eliminar_tarea_propia(self):
        """El usuario autenticado puede editar y eliminar sus propias tareas."""
        tarea = Tarea.objects.create(
            usuario=self.usuario,
            nombre='Tarea original',
            descripcion='Descripción original',
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 2),
            estado=Tarea.ESTADO_PENDIENTE,
        )
        self.client.login(username='usuario@correo.com', password='Password123')

        # Editar
        res_edit = self.client.post(reverse('tarea_editar', kwargs={'pk': tarea.pk}), {
            'nombre': 'Tarea actualizada',
            'descripcion': 'Nueva descripción',
            'fecha_inicio': '2026-12-01',
            'fecha_fin': '2026-12-04',
            'estado': Tarea.ESTADO_COMPLETADA,
        })
        self.assertRedirects(res_edit, reverse('tarea_detalle', kwargs={'pk': tarea.pk}))
        tarea.refresh_from_db()
        self.assertEqual(tarea.nombre, 'Tarea actualizada')
        self.assertEqual(tarea.estado, Tarea.ESTADO_COMPLETADA)

        # Eliminar
        res_del = self.client.post(reverse('tarea_eliminar', kwargs={'pk': tarea.pk}))
        self.assertRedirects(res_del, reverse('tarea_lista'))
        self.assertFalse(Tarea.objects.filter(pk=tarea.pk).exists())

    def test_seguridad_requiere_autenticacion_y_aisla_por_usuario(self):
        """Un visitante sin sesión es redirigido al login y un usuario no puede ver tareas ajenas."""
        tarea_ana = Tarea.objects.create(
            usuario=self.usuario,
            nombre='Tarea privada de Ana',
            descripcion='Solo visible para Ana.',
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 2),
            estado=Tarea.ESTADO_PENDIENTE,
        )

        # Sin iniciar sesión -> redirige al login (302)
        self.assertEqual(self.client.get(reverse('tarea_lista')).status_code, 302)
        self.assertEqual(self.client.get(reverse('tarea_crear')).status_code, 302)
        self.assertEqual(self.client.get(reverse('tarea_calendario')).status_code, 302)

        # Otro usuario autenticado -> no puede consultar ni editar la tarea de Ana (404)
        self.client.login(username='otro@correo.com', password='Password123')
        self.assertEqual(
            self.client.get(reverse('tarea_detalle', kwargs={'pk': tarea_ana.pk})).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse('tarea_editar', kwargs={'pk': tarea_ana.pk})).status_code,
            404,
        )
