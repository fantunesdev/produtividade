from django import forms
from django.core.exceptions import ValidationError

from common.forms import BaseForm
from common.models import Label
from timetrack.services.label import LabelService


class LabelForm(BaseForm):
    class Meta:
        model = Label
        fields = ['name']
        widgets = {'name': forms.TextInput(attrs={'maxlength': 80, 'autofocus': True})}

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['name'].label = 'Nome'
        self.fields['name'].required = True

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        existing = LabelService.get_queryset(self.user).filter(name__iexact=name).exclude(pk=self.instance.pk)
        if existing.exists():
            raise ValidationError('Você já tem uma etiqueta com esse nome.')
        return name
