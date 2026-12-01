from django import forms

from .models import Tarea
from .task_rules import son_fechas_validas


class TareaForm(forms.ModelForm):
    class Meta:
        model = Tarea
        fields = ['nombre', 'descripcion', 'fecha_inicio', 'fecha_fin', 'estado']
        labels = {
            'nombre': 'Nombre de la tarea',
            'descripcion': 'Descripción',
            'fecha_inicio': 'Fecha de inicio',
            'fecha_fin': 'Fecha de fin',
            'estado': 'Estado',
        }
        widgets = {
            'nombre': forms.TextInput(attrs={
                'placeholder': 'Ej. Entregar informe del Sprint 3',
            }),
            'descripcion': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Describe los detalles o pasos de esta tarea...',
            }),
            'fecha_inicio': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'},
            ),
            'fecha_fin': forms.DateInput(
                format='%Y-%m-%d',
                attrs={'type': 'date'},
            ),
            'estado': forms.Select(),
        }
        error_messages = {
            'nombre': {
                'required': 'El nombre de la tarea es obligatorio.',
                'max_length': 'El nombre no puede superar los 150 caracteres.',
            },
            'descripcion': {
                'required': 'La descripción es obligatoria.',
            },
            'fecha_inicio': {
                'required': 'La fecha de inicio es obligatoria.',
                'invalid': 'Ingresa una fecha de inicio válida.',
            },
            'fecha_fin': {
                'required': 'La fecha de fin es obligatoria.',
                'invalid': 'Ingresa una fecha de fin válida.',
            },
            'estado': {
                'required': 'Debes seleccionar un estado.',
                'invalid_choice': 'Selecciona un estado válido.',
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Asegura el formato ISO (YYYY-MM-DD) para el input type="date"
        self.fields['fecha_inicio'].input_formats = ['%Y-%m-%d']
        self.fields['fecha_fin'].input_formats = ['%Y-%m-%d']

    def clean_nombre(self):
        nombre = self.cleaned_data.get('nombre', '').strip()
        if not nombre:
            raise forms.ValidationError('El nombre de la tarea es obligatorio.')
        return nombre

    def clean_descripcion(self):
        descripcion = self.cleaned_data.get('descripcion', '').strip()
        if not descripcion:
            raise forms.ValidationError('La descripción es obligatoria.')
        return descripcion

    def clean(self):
        cleaned = super().clean()
        fecha_inicio = cleaned.get('fecha_inicio')
        fecha_fin = cleaned.get('fecha_fin')

        if fecha_inicio and fecha_fin and not son_fechas_validas(fecha_inicio, fecha_fin):
            self.add_error(
                'fecha_fin',
                'La fecha de fin no puede ser anterior a la fecha de inicio.',
            )
        return cleaned
