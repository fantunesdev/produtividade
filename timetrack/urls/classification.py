from django.urls import path

from timetrack.views import ConceptView, LabelTreeView, TreeRelationDeleteView

urlpatterns = [
    path('conceitos/', ConceptView.as_view(action='list'), name='concept_list'),
    path('conceitos/novo/', ConceptView.as_view(action='create'), name='concept_create'),
    path('conceitos/<int:pk>/editar/', ConceptView.as_view(action='update'), name='concept_update'),
    path('conceitos/<int:pk>/excluir/', ConceptView.as_view(action='delete'), name='concept_delete'),
    path('arvores/', LabelTreeView.as_view(action='list'), name='tree_list'),
    path('arvores/nova/', LabelTreeView.as_view(action='create'), name='tree_create'),
    path('arvores/<int:pk>/', LabelTreeView.as_view(action='detail'), name='tree_detail'),
    path('arvores/<int:pk>/editar/', LabelTreeView.as_view(action='update'), name='tree_update'),
    path('arvores/<int:pk>/excluir/', LabelTreeView.as_view(action='delete'), name='tree_delete'),
    path('arvores/<int:pk>/relacoes/<int:relation_id>/excluir/', TreeRelationDeleteView.as_view(), name='tree_relation_delete'),
]
