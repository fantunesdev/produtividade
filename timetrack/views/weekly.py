from collections import defaultdict
from datetime import date, timedelta

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.views import View

from timetrack.formatting import format_duration
from timetrack.models import TimeEntry
from timetrack.services import ClassificationService, RecordService, TimeEntryService


class WeeklyOverviewView(LoginRequiredMixin, View):
    login_url = '/login/'

    def get(self, request, year=None, week=None):
        today = timezone.localdate()
        current_year, current_week, _ = today.isocalendar()
        year = current_year if year is None else year
        week = current_week if week is None else week
        try:
            week_start = date.fromisocalendar(year, week, 1)
        except ValueError as error:
            raise Http404 from error
        week_end = week_start + timedelta(days=7)
        entries = list(TimeEntryService.get_queryset(request.user).filter(
            occurred_on__gte=week_start, occurred_on__lt=week_end,
        ))
        records = RecordService.get_queryset(request.user).filter(
            occurred_on__gte=week_start, occurred_on__lt=week_end,
        )
        now, rows, total_seconds = timezone.now(), [], 0
        label_totals, concept_totals = defaultdict(int), defaultdict(int)
        for entry in entries:
            seconds = entry.current_duration_seconds(now)
            total_seconds += seconds
            effective_labels = ClassificationService.effective_labels(entry)
            effective_concepts = ClassificationService.effective_concepts(entry)
            rows.append({
                'entry': entry, 'duration_seconds': seconds, 'duration_label': format_duration(seconds),
                'effective_labels': sorted(effective_labels, key=lambda item: (item.name.casefold(), item.pk)),
                'effective_concepts': sorted(effective_concepts, key=lambda item: (item.name.casefold(), item.pk)),
            })
            for label in effective_labels:
                label_totals[label] += seconds
            for concept in effective_concepts:
                concept_totals[concept] += seconds
        ordered_labels = sorted(label_totals.items(), key=lambda item: (-item[1], item[0].name.casefold()))
        ordered_concepts = sorted(concept_totals.items(), key=lambda item: (-item[1], item[0].name.casefold()))
        grouping = 'labels' if request.GET.get('agrupar') == 'etiquetas' else 'concepts'
        selected_items = ordered_concepts if grouping == 'concepts' else ordered_labels
        selected_totals = [
            {'name': item.name, 'pk': item.pk, 'seconds': seconds, 'duration_label': format_duration(seconds)}
            for item, seconds in selected_items
        ]
        previous_week, next_week = week_start - timedelta(days=7), week_start + timedelta(days=7)
        running_entry = TimeEntryService.get_queryset(request.user).filter(status=TimeEntry.Status.RUNNING).first()
        return render(request, 'timetrack/week/overview.html', {
            'entries': rows, 'week_start': week_start, 'week_end': week_end - timedelta(days=1),
            'records': records,
            'iso_year': year, 'iso_week': week,
            'previous_year': previous_week.isocalendar().year, 'previous_week': previous_week.isocalendar().week,
            'next_year': next_week.isocalendar().year, 'next_week': next_week.isocalendar().week,
            'total_seconds': total_seconds, 'total_label': format_duration(total_seconds),
            'label_totals': [
                {
                    'label': label,
                    'seconds': seconds,
                    'hours': round(seconds / 3600, 2),
                    'duration_label': format_duration(seconds),
                }
                for label, seconds in ordered_labels
            ],
            'chart_labels': [item.name for item, _ in (ordered_concepts if grouping == 'concepts' else ordered_labels)],
            'chart_hours': [round(seconds / 3600, 2) for _, seconds in (ordered_concepts if grouping == 'concepts' else ordered_labels)],
            'concept_totals': [
                {'concept': concept, 'seconds': seconds, 'duration_label': format_duration(seconds)}
                for concept, seconds in ordered_concepts
            ],
            'chart_concept_names': [concept.name for concept, _ in ordered_concepts],
            'chart_concept_hours': [round(seconds / 3600, 2) for _, seconds in ordered_concepts],
            'grouping': grouping,
            'selected_totals': selected_totals,
            'running_entry': running_entry,
        })
