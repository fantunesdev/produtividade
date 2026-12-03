from django.urls import path

from timetrack.views import WeeklyOverviewView

urlpatterns = [
    path('', WeeklyOverviewView.as_view(), name='week_current'),
    path('semana/<int:year>/<int:week>/', WeeklyOverviewView.as_view(), name='week'),
]
