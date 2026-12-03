from django.urls import path

from timetrack.views import (
    SessionDeleteModalView, SessionDuplicateView, SessionEditModalView, SessionModalDetailView, SessionQuickCreateView, TimeEntryView, TimerActionView,
)

urlpatterns = [
    path('sessoes/nova/', TimeEntryView.as_view(action='create'), name='session_create'),
    path('sessoes/rapida/', SessionQuickCreateView.as_view(), name='session_quick_create'),
    path('sessoes/<int:pk>/detalhe/modal/', SessionModalDetailView.as_view(), name='session_modal_detail'),
    path('sessoes/<int:pk>/editar/modal/', SessionEditModalView.as_view(), name='session_edit_modal'),
    path('sessoes/<int:pk>/excluir/modal/', SessionDeleteModalView.as_view(), name='session_delete_modal'),
    path('sessoes/<int:pk>/duplicar/', SessionDuplicateView.as_view(), name='session_duplicate'),
    path('sessoes/<int:pk>/editar/', TimeEntryView.as_view(action='update'), name='session_update'),
    path('sessoes/<int:pk>/cronometro/<str:action>/', TimerActionView.as_view(), name='timer_action'),
]
