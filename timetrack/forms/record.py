from django import forms

from common.forms import BaseForm
from timetrack.models import Record


class RecordForm(BaseForm):
    class Meta:
        model = Record
        fields = ['content', 'occurred_on']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 6}),
            'occurred_on': forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].label = 'Conteúdo'
        self.fields['occurred_on'].label = 'Data do acontecimento'
