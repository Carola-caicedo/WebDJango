import calendar
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache

from .forms import TareaForm
from .models import Tarea
from .task_rules import tarea_en_fecha

MESES_ES = [
    '',
    'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
    'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre',
]
DIAS_SEMANA_ES = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']


def _construir_calendario(usuario, anio: int, mes: int):
    hoy = timezone.localdate()
    cal = calendar.Calendar(firstweekday=0)  # Lunes como primer día de la semana
    semanas_fechas = cal.monthdatescalendar(anio, mes)

    primer_dia = semanas_fechas[0][0]
    ultimo_dia = semanas_fechas[-1][-1]

    tareas_rango = list(
        Tarea.objects.filter(
            usuario=usuario,
            fecha_inicio__lte=ultimo_dia,
            fecha_fin__gte=primer_dia,
        )
    )

    semanas = []
    for semana in semanas_fechas:
        celdas = []
        for dia in semana:
            tareas_del_dia = [
                t for t in tareas_rango
                if tarea_en_fecha(t.fecha_inicio, t.fecha_fin, dia)
            ]
            celdas.append({
                'fecha': dia,
                'es_mes_actual': dia.month == mes,
                'es_hoy': dia == hoy,
                'tareas': tareas_del_dia,
            })
        semanas.append(celdas)

    if mes == 1:
        anio_ant, mes_ant = anio - 1, 12
    else:
        anio_ant, mes_ant = anio, mes - 1

    if mes == 12:
        anio_sig, mes_sig = anio + 1, 1
    else:
        anio_sig, mes_sig = anio, mes + 1

    return {
        'semanas': semanas,
        'anio': anio,
        'mes': mes,
        'nombre_mes': MESES_ES[mes],
        'dias_semana': DIAS_SEMANA_ES,
        'anio_ant': anio_ant,
        'mes_ant': mes_ant,
        'anio_sig': anio_sig,
        'mes_sig': mes_sig,
        'hoy': hoy,
        'tareas_mes': tareas_rango,
    }


@never_cache
@login_required
def lista_tareas_view(request):
    estado_filtro = request.GET.get('estado', '').strip()
    todas_tareas = Tarea.objects.filter(usuario=request.user)

    estados_validos = {codigo for codigo, _ in Tarea.ESTADOS}
    if estado_filtro in estados_validos:
        tareas = todas_tareas.filter(estado=estado_filtro)
    else:
        estado_filtro = ''
        tareas = todas_tareas

    resumen = {
        'total': todas_tareas.count(),
        'pendientes': todas_tareas.filter(estado=Tarea.ESTADO_PENDIENTE).count(),
        'en_progreso': todas_tareas.filter(estado=Tarea.ESTADO_EN_PROGRESO).count(),
        'completadas': todas_tareas.filter(estado=Tarea.ESTADO_COMPLETADA).count(),
    }

    return render(request, 'tareas/lista.html', {
        'tareas': tareas,
        'estado_filtro': estado_filtro,
        'estados': Tarea.ESTADOS,
        'resumen': resumen,
    })


@never_cache
@login_required
def calendario_tareas_view(request):
    hoy = timezone.localdate()
    try:
        anio = int(request.GET.get('anio', hoy.year))
        mes = int(request.GET.get('mes', hoy.month))
        if not (1900 <= anio <= 2100 and 1 <= mes <= 12):
            raise ValueError
    except (TypeError, ValueError):
        anio, mes = hoy.year, hoy.month

    contexto = _construir_calendario(request.user, anio, mes)
    return render(request, 'tareas/calendario.html', contexto)


@never_cache
@login_required
def crear_tarea_view(request):
    if request.method == 'POST':
        form = TareaForm(request.POST)
        if form.is_valid():
            tarea = form.save(commit=False)
            tarea.usuario = request.user
            tarea.save()
            messages.success(request, f'Tarea "{tarea.nombre}" creada con éxito.')
            return redirect('tarea_lista')
    else:
        initial = {}
        fecha_param = request.GET.get('fecha')
        if fecha_param:
            try:
                fecha_obj = date.fromisoformat(fecha_param)
                initial['fecha_inicio'] = fecha_obj
                initial['fecha_fin'] = fecha_obj
            except ValueError:
                pass
        form = TareaForm(initial=initial)

    return render(request, 'tareas/formulario.html', {
        'form': form,
        'titulo': 'Nueva tarea',
        'boton_texto': 'Guardar tarea',
        'modo': 'crear',
    })


@never_cache
@login_required
def detalle_tarea_view(request, pk):
    tarea = get_object_or_404(Tarea, pk=pk, usuario=request.user)
    return render(request, 'tareas/detalle.html', {'tarea': tarea})


@never_cache
@login_required
def editar_tarea_view(request, pk):
    tarea = get_object_or_404(Tarea, pk=pk, usuario=request.user)
    if request.method == 'POST':
        form = TareaForm(request.POST, instance=tarea)
        if form.is_valid():
            form.save()
            messages.success(request, f'Tarea "{tarea.nombre}" actualizada con éxito.')
            return redirect('tarea_detalle', pk=tarea.pk)
    else:
        form = TareaForm(instance=tarea)

    return render(request, 'tareas/formulario.html', {
        'form': form,
        'tarea': tarea,
        'titulo': 'Editar tarea',
        'boton_texto': 'Guardar cambios',
        'modo': 'editar',
    })


@never_cache
@login_required
def eliminar_tarea_view(request, pk):
    tarea = get_object_or_404(Tarea, pk=pk, usuario=request.user)
    if request.method == 'POST':
        nombre = tarea.nombre
        tarea.delete()
        messages.success(request, f'Tarea "{nombre}" eliminada con éxito.')
        return redirect('tarea_lista')

    return render(request, 'tareas/confirmar_eliminar.html', {'tarea': tarea})


@never_cache
@login_required
def admin_task_list(request):
    if not request.user.is_staff:
        raise PermissionDenied
    tareas = Tarea.objects.select_related('usuario').all()
    return render(request, 'tareas/admin_lista.html', {'tareas': tareas})
