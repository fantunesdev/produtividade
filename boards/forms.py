from django import forms
from django.contrib.auth import get_user_model

from .models import Board, BoardList, Card, CardLabel

User = get_user_model()


class BoardForm(forms.ModelForm):
    class Meta:
        model = Board
        fields = ['name', 'description']
        labels = {'name': 'Nome do quadro', 'description': 'Descrição'}
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'autofocus': True}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class BoardListForm(forms.ModelForm):
    class Meta:
        model = BoardList
        fields = ['name']
        labels = {'name': 'Nome da lista'}
        widgets = {'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nova lista'})}


class CardForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ['title', 'description', 'due_date']
        labels = {'title': 'Título', 'description': 'Descrição', 'due_date': 'Prazo'}
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class CardTitleForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ['title']
        widgets = {'title': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 200})}


class CardDescriptionForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ['description']
        widgets = {'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5})}


class ShareBoardForm(forms.Form):
    username = forms.CharField(
        label='Nome de usuário',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Usuário do MyProd'}),
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        try:
            return User.objects.get(username__iexact=username)
        except User.DoesNotExist as error:
            raise forms.ValidationError('Não encontramos esse usuário.') from error


class CardDueDateForm(forms.ModelForm):
    class Meta:
        model = Card
        fields = ['due_date']
        labels = {'due_date': 'Data de entrega'}
        widgets = {'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})}


class ChecklistForm(forms.Form):
    title = forms.CharField(
        label='Título', max_length=120, initial='Checklist',
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )


class ChecklistItemForm(forms.Form):
    text = forms.CharField(
        label='Item', max_length=500,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )
    due_date = forms.DateField(
        label='Data de entrega', required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
    )


class CommentForm(forms.Form):
    text = forms.CharField(
        label='Comentário', max_length=5000,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Escreva um comentário...'}),
    )


class AttachmentForm(forms.Form):
    file = forms.FileField(label='Arquivo', widget=forms.ClearableFileInput(attrs={'class': 'form-control'}))

    def clean_file(self):
        uploaded_file = self.cleaned_data['file']
        if uploaded_file.size > 25 * 1024 * 1024:
            raise forms.ValidationError('O arquivo deve ter no máximo 25 MB.')
        return uploaded_file


class CardLabelForm(forms.ModelForm):
    color = forms.RegexField(
        regex=r'^#[0-9A-Fa-f]{6}$',
        error_messages={'invalid': 'Escolha uma cor válida.'},
        widget=forms.HiddenInput(),
    )

    class Meta:
        model = CardLabel
        fields = ['name', 'color']
        labels = {'name': 'Nome da etiqueta', 'color': 'Cor'}
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 80}),
            'color': forms.HiddenInput(),
        }
