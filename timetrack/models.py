from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from common.models import Label


class TimeEntry(models.Model):
    class Status(models.TextChoices):
        RUNNING = 'running', 'Running'
        PAUSED = 'paused', 'Paused'
        COMPLETED = 'completed', 'Completed'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='timetrack_entries')
    description = models.TextField()
    notes = models.TextField(blank=True)
    occurred_on = models.DateField(default=timezone.localdate)
    duration_seconds = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.COMPLETED)
    timer_started_at = models.DateTimeField(blank=True, null=True)
    labels = models.ManyToManyField(Label, blank=True, related_name='time_entries', verbose_name='etiquetas')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-occurred_on', '-created_at', '-id']
        constraints = [
            models.CheckConstraint(condition=Q(duration_seconds__gte=0), name='timetrack_entry_duration_nonnegative'),
        ]

    def __str__(self):
        return self.description[:80]

    def current_duration_seconds(self, now=None):
        duration = self.duration_seconds
        if self.status == self.Status.RUNNING and self.timer_started_at:
            now = now or timezone.now()
            duration += max(0, int((now - self.timer_started_at).total_seconds()))
        return duration


class Record(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='timetrack_records')
    content = models.TextField()
    occurred_on = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-occurred_on', '-created_at', '-id']

    def __str__(self):
        return self.content[:80]
