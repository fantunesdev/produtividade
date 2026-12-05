from django import forms
from django.core.exceptions import ValidationError

from common.forms import BaseForm
from common.models import Label
from timetrack.models import Concept, LabelTree, LabelTreeRelation
from timetrack.services.label import LabelService


class ConceptForm(BaseForm):
    labels = forms.ModelMultipleChoiceField(
        label='Etiquetas abrangentes', queryset=Label.objects.none(), required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text='Uma sessão com uma etiqueta específica relacionada a estas etiquetas também será associada ao conceito.',
    )

    class Meta:
        model = Concept
        fields = ['name', 'description', 'labels']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['labels'].queryset = LabelService.get_queryset(user)
        self.fields['name'].label = 'Nome'
        self.fields['description'].label = 'Descrição'

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        matches = Concept.objects.filter(owner=self.user, name__iexact=name)
        if self.instance.pk:
            matches = matches.exclude(pk=self.instance.pk)
        if matches.exists():
            raise ValidationError('Você já tem um conceito com este nome.')
        return name


class LabelTreeForm(BaseForm):
    class Meta:
        model = LabelTree
        fields = ['name', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['name'].label = 'Nome'
        self.fields['description'].label = 'Descrição'

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        matches = LabelTree.objects.filter(owner=self.user, name__iexact=name)
        if self.instance.pk:
            matches = matches.exclude(pk=self.instance.pk)
        if matches.exists():
            raise ValidationError('Você já tem uma árvore com este nome.')
        return name


class LabelTreeRelationForm(BaseForm):
    class Meta:
        model = LabelTreeRelation
        fields = ['source_label', 'related_label']

    def __init__(self, *args, user, tree, **kwargs):
        self.user, self.tree = user, tree
        super().__init__(*args, **kwargs)
        labels = LabelService.get_queryset(user)
        self.fields['source_label'].queryset = labels
        self.fields['related_label'].queryset = labels
        self.fields['source_label'].label = 'Etiqueta específica'
        self.fields['related_label'].label = 'Etiqueta abrangente adicionada'

    def clean(self):
        data = super().clean()
        if data.get('source_label') and data.get('related_label'):
            if self.tree.relations.filter(
                source_label=data['source_label'], related_label=data['related_label'],
            ).exists():
                self.add_error(None, 'Esta associação já existe nesta Tree.')
            relation = LabelTreeRelation(
                tree=self.tree, source_label=data['source_label'], related_label=data['related_label'],
            )
            try:
                relation.clean()
            except ValidationError as error:
                self.add_error(None, error)
        return data
