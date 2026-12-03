from django.urls import path

from timetrack.views import RecordModalCreateView, RecordView

urlpatterns = [
    path('registros/', RecordView.as_view(action='list'), name='record_list'),
    path('registros/criar-rapido/', RecordModalCreateView.as_view(), name='record_modal_create'),
    path('registros/novo/', RecordView.as_view(action='create'), name='record_create'),
    path('registros/<int:pk>/editar/', RecordView.as_view(action='update'), name='record_update'),
    path('registros/<int:pk>/excluir/', RecordView.as_view(action='delete'), name='record_delete'),
]
