from django import forms
from django.contrib.auth import get_user_model

from .models import Board, BoardList, Card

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
