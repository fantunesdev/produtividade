from django.conf import settings
from django.db import models


class Board(models.Model):
    name = models.CharField('nome', max_length=120)
    description = models.TextField('descrição', blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_boards',
        verbose_name='proprietário',
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name='shared_boards',
        verbose_name='membros',
    )
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        ordering = ['name', 'id']
        verbose_name = 'quadro'
        verbose_name_plural = 'quadros'

    def __str__(self):
        return self.name


class BoardList(models.Model):
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name='lists')
    name = models.CharField('nome', max_length=120)
    position = models.PositiveIntegerField('posição', default=0)
    created_at = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        ordering = ['position', 'id']
        verbose_name = 'lista'
        verbose_name_plural = 'listas'

    def __str__(self):
        return self.name


class Card(models.Model):
    board_list = models.ForeignKey(BoardList, on_delete=models.CASCADE, related_name='cards')
    title = models.CharField('título', max_length=200)
    description = models.TextField('descrição', blank=True)
    due_date = models.DateField('prazo', blank=True, null=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='created_cards',
        verbose_name='criado por',
    )
    position = models.PositiveIntegerField('posição', default=0)
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        ordering = ['position', 'id']
        verbose_name = 'cartão'
        verbose_name_plural = 'cartões'

    def __str__(self):
        return self.title
