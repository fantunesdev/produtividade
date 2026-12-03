from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models

from common.models import Label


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
    labels = models.ManyToManyField(Label, through='BoardLabel', related_name='boards', blank=True)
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


class BoardLabel(models.Model):
    COLOR_PALETTE = [
        ('#61BD4F', 'Verde'),
        ('#F2D600', 'Amarelo'),
        ('#FF9F1A', 'Laranja'),
        ('#EB5A46', 'Vermelho'),
        ('#C377E0', 'Roxo'),
        ('#0079BF', 'Azul'),
        ('#00C2E0', 'Ciano'),
        ('#51E898', 'Menta'),
        ('#344563', 'Azul-escuro'),
        ('#B3BAC5', 'Cinza'),
    ]

    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name='label_links')
    label = models.ForeignKey(Label, on_delete=models.CASCADE, related_name='board_links')
    color = models.CharField(
        'cor', max_length=7, default='#61BD4F',
        validators=[RegexValidator(
            regex=r'^#[0-9A-Fa-f]{6}$',
            message='Informe uma cor hexadecimal no formato #RRGGBB.',
        )],
    )
    created_at = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        ordering = ['label__name', 'id']
        constraints = [models.UniqueConstraint(fields=['board', 'label'], name='board_label_link_uniq')]

    def __str__(self):
        return f'{self.board}: {self.label}'


class Card(models.Model):
    board_list = models.ForeignKey(BoardList, on_delete=models.CASCADE, related_name='cards')
    title = models.CharField('título', max_length=200)
    description = models.TextField('descrição', blank=True)
    due_date = models.DateField('prazo', blank=True, null=True)
    labels = models.ManyToManyField(Label, blank=True, related_name='cards', verbose_name='etiquetas')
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

    @property
    def checklist_stats(self):
        items = [item for checklist in self.checklists.all() for item in checklist.items.all()]
        return {
            'done': sum(item.is_completed for item in items),
            'total': len(items),
        }

    @property
    def comment_count(self):
        return len(self.comments.all())

    @property
    def attachment_count(self):
        return len(self.attachments.all())


class CardChecklist(models.Model):
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name='checklists')
    title = models.CharField('título', max_length=120, default='Checklist')
    position = models.PositiveIntegerField('posição', default=0)
    created_at = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        ordering = ['position', 'id']
        verbose_name = 'checklist'
        verbose_name_plural = 'checklists'

    def __str__(self):
        return self.title

    @property
    def completed_count(self):
        return sum(item.is_completed for item in self.items.all())

    @property
    def completed_percent(self):
        items = list(self.items.all())
        return round(100 * sum(item.is_completed for item in items) / len(items)) if items else 0


class CardChecklistItem(models.Model):
    checklist = models.ForeignKey(CardChecklist, on_delete=models.CASCADE, related_name='items')
    text = models.CharField('texto', max_length=500)
    due_date = models.DateField('prazo', blank=True, null=True)
    is_completed = models.BooleanField('concluído', default=False)
    position = models.PositiveIntegerField('posição', default=0)
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        ordering = ['position', 'id']
        verbose_name = 'item da checklist'
        verbose_name_plural = 'itens da checklist'

    def __str__(self):
        return self.text


class CardComment(models.Model):
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='board_card_comments')
    text = models.TextField('comentário')
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'comentário'
        verbose_name_plural = 'comentários'

    def __str__(self):
        return f'{self.user}: {self.text[:60]}'


class CardAttachment(models.Model):
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name='attachments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='board_card_attachments')
    file = models.FileField('arquivo', upload_to='boards/attachments/%Y/%m/')
    original_name = models.CharField('nome original', max_length=255)
    uploaded_at = models.DateTimeField('enviado em', auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at', '-id']
        verbose_name = 'anexo'
        verbose_name_plural = 'anexos'

    def __str__(self):
        return self.original_name


class CardActivity(models.Model):
    class ActivityType(models.TextChoices):
        CREATED = 'created', 'criou o cartão'
        MOVED = 'moved', 'moveu o cartão'
        UPDATED = 'updated', 'editou o cartão'
        DUE_DATE_SET = 'due_date_set', 'alterou a data de entrega'
        CHECKLIST_ADDED = 'checklist_added', 'adicionou uma checklist'
        COMMENTED = 'commented', 'comentou no cartão'
        ATTACHMENT_ADDED = 'attachment_added', 'adicionou um anexo'

    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name='activities')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='board_card_activities')
    activity_type = models.CharField('tipo', max_length=32, choices=ActivityType.choices)
    details = models.CharField('detalhes', max_length=255, blank=True)
    from_list = models.ForeignKey(BoardList, on_delete=models.SET_NULL, null=True, blank=True, related_name='card_activity_from')
    to_list = models.ForeignKey(BoardList, on_delete=models.SET_NULL, null=True, blank=True, related_name='card_activity_to')
    created_at = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        verbose_name = 'atividade do cartão'
        verbose_name_plural = 'atividades do cartão'
