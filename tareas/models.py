from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from .task_rules import son_fechas_validas


class Tarea(models.Model):
    ESTADO_PENDIENTE = 'pendiente'
    ESTADO_EN_PROGRESO = 'en_progreso'
    ESTADO_COMPLETADA = 'completada'

    ESTADOS = [
        (ESTADO_PENDIENTE, 'Pendiente'),
        (ESTADO_EN_PROGRESO, 'En progreso'),
        (ESTADO_COMPLETADA, 'Completada'),
    ]

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tareas',
    )
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField()
    fecha_inicio = models.DateField()
    fecha_fin = models.DateField()
    estado = models.CharField(
        max_length=20,
        choices=ESTADOS,
        default=ESTADO_PENDIENTE,
    )
    creada_en = models.DateTimeField(auto_now_add=True)
    actualizada_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['fecha_inicio', 'fecha_fin', 'id']
        verbose_name = 'Tarea'
        verbose_name_plural = 'Tareas'

    def clean(self):
        super().clean()
        if self.fecha_inicio and self.fecha_fin and not son_fechas_validas(self.fecha_inicio, self.fecha_fin):
            raise ValidationError({
                'fecha_fin': 'La fecha de fin no puede ser anterior a la fecha de inicio.'
            })

    @property
    def duracion_dias(self):
        if self.fecha_inicio and self.fecha_fin:
            return (self.fecha_fin - self.fecha_inicio).days + 1
        return 0

    def __str__(self):
        return f'{self.nombre} ({self.get_estado_display()})'
