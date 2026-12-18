from django.urls import path
from . import views

app_name = 'agenda'

urlpatterns = [
    path('', views.index, name='index'),
    path('dashboard/', views.index, name='dashboard'),

    # Eventos (Compromissos e Avaliações)
    path('eventos/novo/', views.criar_evento, name='criar_evento'),
    path('eventos/<int:pk>/editar/', views.editar_evento, name='editar_evento'),
    path('eventos/<int:pk>/excluir/', views.excluir_evento, name='excluir_evento'),
    path('compromissos/', views.meus_compromissos, name='meus_compromissos'),
    path('avaliacoes/', views.avaliacoes, name='avaliacoes'),

    # Turmas (aceita tanto listar_turmas quanto minhas_turmas)
    path('turmas/', views.minhas_turmas, name='listar_turmas'),
    path('turmas/lista/', views.minhas_turmas, name='minhas_turmas'),
    path('turmas/nova/', views.nova_turma, name='nova_turma'),
    path('turmas/<int:pk>/excluir/', views.excluir_turma, name='excluir_turma'),
]