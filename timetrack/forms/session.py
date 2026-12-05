from decimal import Decimal

from django import forms
from django.db.models import Q

from common.forms import BaseForm
from common.models import Label
from timetrack.models import Concept, TimeEntry
from timetrack.services.concept import ConceptService
from timetrack.services.label import LabelService


class TimeEntryForm(BaseForm):
    duration_minutes = forms.DecimalField(
        label='Duração (minutos)', required=False, min_value=Decimal('0.009'),
        max_digits=9, decimal_places=3,
        widget=forms.NumberInput(attrs={'step': '0.001', 'min': '0.009'}),
    )

    class Meta:
        model = TimeEntry
        fields = ['description', 'notes', 'occurred_on', 'labels', 'concepts']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
            'notes': forms.Textarea(attrs={'rows': 4}),
            'occurred_on': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
            'labels': forms.CheckboxSelectMultiple(),
            'concepts': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, user, timer_mode=False, include_duration=True, **kwargs):
        self.user = user
        self.timer_mode = timer_mode
        super().__init__(*args, **kwargs)
        labels = LabelService.get_queryset(user)
        if self.instance and self.instance.pk:
            labels = Label.objects.filter(
                Q(pk__in=labels) | Q(pk__in=self.instance.labels.all())
            ).distinct()
        self.fields['labels'].queryset = labels
        concepts = ConceptService.get_queryset(user)
        if self.instance and self.instance.pk:
            concepts = concepts | Concept.objects.filter(pk__in=self.instance.concepts.all())
        self.fields['concepts'].queryset = concepts.distinct()
        self.fields['description'].label = 'Descrição'
        self.fields['notes'].label = 'Anotações'
        self.fields['occurred_on'].label = 'Data'
        self.fields['labels'].label = 'Etiquetas'
        self.fields['concepts'].label = 'Conceitos'
        self.fields['concepts'].help_text = 'Conceitos escolhidos diretamente. Etiquetas relacionadas também podem associar conceitos automaticamente.'
        self.fields['duration_minutes'].help_text = 'Usada no lançamento manual; o cronômetro ignora este valor.'
        if not include_duration:
            self.fields.pop('duration_minutes')
        elif self.instance and self.instance.pk and not self.is_bound:
            self.initial['duration_minutes'] = Decimal(self.instance.duration_seconds) / Decimal(60)
        if 'duration_minutes' in self.fields:
            self.fields['duration_minutes'].required = not timer_mode
