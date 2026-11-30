from django.urls import path

from .views import (
    BoardActionView, BoardCreateView, BoardDeleteView, BoardDetailView,
    BoardListView, BoardUpdateView, CardCreateView, CardDeleteView,
    CardMoveView, CardUpdateView,
)

urlpatterns = [
    path('', BoardListView.as_view(), name='board_list'),
    path('criar/', BoardCreateView.as_view(), name='board_create'),
    path('<int:pk>/', BoardDetailView.as_view(), name='board_detail'),
    path('<int:pk>/editar/', BoardUpdateView.as_view(), name='board_update'),
    path('<int:pk>/excluir/', BoardDeleteView.as_view(), name='board_delete'),
    path('<int:pk>/<str:action>/', BoardActionView.as_view(), name='board_action'),
    path('listas/<int:list_pk>/cartoes/criar/', CardCreateView.as_view(), name='card_create'),
    path('cartoes/<int:pk>/editar/', CardUpdateView.as_view(), name='card_update'),
    path('cartoes/<int:pk>/excluir/', CardDeleteView.as_view(), name='card_delete'),
    path('cartoes/<int:pk>/mover/', CardMoveView.as_view(), name='card_move'),
]
