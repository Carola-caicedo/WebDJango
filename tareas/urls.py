from django.urls import path
from . import views

urlpatterns = [
    path('', views.lista_tareas_view, name='tarea_lista'),
    path('calendario/', views.calendario_tareas_view, name='tarea_calendario'),
    path('crear/', views.crear_tarea_view, name='tarea_crear'),
    path('<int:pk>/', views.detalle_tarea_view, name='tarea_detalle'),
    path('<int:pk>/editar/', views.editar_tarea_view, name='tarea_editar'),
    path('<int:pk>/eliminar/', views.eliminar_tarea_view, name='tarea_eliminar'),
    path('admin-tareas/', views.admin_task_list, name='admin_task_list'),
]
