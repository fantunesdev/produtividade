from django.urls import path

from . import classification, labels, records, sessions, weekly

app_name = 'timetrack'
urlpatterns = [
    *weekly.urlpatterns,
    *sessions.urlpatterns,
    *labels.urlpatterns,
    *records.urlpatterns,
    *classification.urlpatterns,
]
