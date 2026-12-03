from django.urls import path

from timetrack.views import QuickLabelCreateView, LabelView

urlpatterns = [
    path('etiquetas/', LabelView.as_view(action='list'), name='label_list'),
    path('etiquetas/criar-rapido/', QuickLabelCreateView.as_view(), name='label_quick_create'),
    path('etiquetas/nova/', LabelView.as_view(action='create'), name='label_create'),
    path('etiquetas/<int:pk>/editar/', LabelView.as_view(action='update'), name='label_update'),
    path('etiquetas/<int:pk>/excluir/', LabelView.as_view(action='delete'), name='label_delete'),
]
