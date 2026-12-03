from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from common.services import BaseService
from timetrack.models import TimeEntry


def duration_seconds_from_minutes(minutes):
    return int((minutes * Decimal(60)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


class ActiveTimerExists(Exception):
    pass


class InvalidTimerState(Exception):
    pass


class TimeEntryService(BaseService):
    model = TimeEntry

    @classmethod
    def get_queryset(cls, user=None):
        return super().get_queryset(user).prefetch_related('labels')

    @classmethod
    @transaction.atomic
    def create(cls, form, user=None, **kwargs):
        timer_mode = getattr(form, 'timer_mode', False)
        if timer_mode:
            cls._lock_user(user)
            if TimeEntry.objects.filter(user=user, status=TimeEntry.Status.RUNNING).exists():
                raise ValidationError('Pause ou finalize a sessão em andamento antes de iniciar outro cronômetro.')
            form.instance.duration_seconds = 0
            form.instance.status = TimeEntry.Status.COMPLETED
            form.instance.timer_started_at = None
        else:
            form.instance.duration_seconds = duration_seconds_from_minutes(form.cleaned_data['duration_minutes'])
            form.instance.status = TimeEntry.Status.COMPLETED
            form.instance.timer_started_at = None
        entry = super().create(form, user=user, **kwargs)
        if timer_mode:
            cls._activate_locked(entry, timezone.now())
        return entry

    @classmethod
    @transaction.atomic
    def update(cls, form, instance, user=None):
        if 'duration_minutes' in form.cleaned_data:
            form.instance.duration_seconds = duration_seconds_from_minutes(form.cleaned_data['duration_minutes'])
        return super().update(form, instance, user=user)

    @classmethod
    @transaction.atomic
    def start_timer(cls, entry, user, now=None):
        cls._lock_user(user)
        if TimeEntry.objects.filter(user=user, status=TimeEntry.Status.RUNNING).exclude(pk=entry.pk).exists():
            raise ActiveTimerExists
        if entry.pk is None:
            cls.verify_user_field(entry, user)
            entry.duration_seconds = 0
            entry.status = TimeEntry.Status.COMPLETED
            entry.timer_started_at = None
            entry.save()
        elif entry.user_id != user.pk:
            raise ValidationError('Esta sessão pertence a outra pessoa.')
        return cls._activate_locked(entry, now or timezone.now())

    @classmethod
    @transaction.atomic
    def change_timer_state(cls, entry_id, user, action, now=None):
        cls._lock_user(user)
        entry = TimeEntry.objects.select_for_update().get(pk=entry_id, user=user)
        now = now or timezone.now()
        if action == 'pause' and entry.status == TimeEntry.Status.RUNNING:
            entry.duration_seconds += max(0, int((now - entry.timer_started_at).total_seconds()))
            entry.timer_started_at = None
            entry.status = TimeEntry.Status.PAUSED
        elif action == 'resume' and entry.status == TimeEntry.Status.PAUSED:
            if TimeEntry.objects.filter(user=user, status=TimeEntry.Status.RUNNING).exclude(pk=entry.pk).exists():
                raise ActiveTimerExists
            entry.timer_started_at = now
            entry.status = TimeEntry.Status.RUNNING
        elif action == 'finish' and entry.status in (TimeEntry.Status.RUNNING, TimeEntry.Status.PAUSED):
            if entry.status == TimeEntry.Status.RUNNING:
                entry.duration_seconds += max(0, int((now - entry.timer_started_at).total_seconds()))
            entry.timer_started_at = None
            entry.status = TimeEntry.Status.COMPLETED
        else:
            raise InvalidTimerState
        entry.save(update_fields=['duration_seconds', 'timer_started_at', 'status', 'updated_at'])
        return entry

    @classmethod
    def _lock_user(cls, user):
        if user is None or not getattr(user, 'is_authenticated', False):
            raise ValidationError('É necessário estar autenticado.')
        get_user_model().objects.select_for_update().get(pk=user.pk)

    @staticmethod
    def _activate_locked(entry, now):
        entry.duration_seconds = 0
        entry.status = TimeEntry.Status.RUNNING
        entry.timer_started_at = now
        entry.save(update_fields=['duration_seconds', 'status', 'timer_started_at', 'updated_at'])
        return entry
