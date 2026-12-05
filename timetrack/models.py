from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from common.models import Label


class Concept(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='timetrack_concepts',
        verbose_name='proprietário',
    )
    name = models.CharField('nome', max_length=120)
    description = models.TextField('descrição', blank=True)
    labels = models.ManyToManyField(
        Label, through='ConceptLabel', related_name='concepts', blank=True, verbose_name='etiquetas abrangentes',
    )
    created_at = models.DateTimeField('criado em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        ordering = ['name', 'id']
        constraints = [models.UniqueConstraint(fields=['owner', 'name'], name='timetrack_concept_owner_name_uniq')]
        verbose_name = 'conceito'
        verbose_name_plural = 'conceitos'

    def __str__(self):
        return self.name


class ConceptLabel(models.Model):
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE, related_name='label_links')
    label = models.ForeignKey(Label, on_delete=models.CASCADE, related_name='concept_links')
    created_at = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        ordering = ['label__name', 'id']
        constraints = [models.UniqueConstraint(fields=['concept', 'label'], name='timetrack_concept_label_uniq')]


class LabelTree(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='timetrack_label_trees',
        verbose_name='proprietário',
    )
    name = models.CharField('nome', max_length=120)
    description = models.TextField('descrição', blank=True)
    created_at = models.DateTimeField('criada em', auto_now_add=True)
    updated_at = models.DateTimeField('atualizada em', auto_now=True)

    class Meta:
        ordering = ['name', 'id']
        constraints = [models.UniqueConstraint(fields=['owner', 'name'], name='timetrack_tree_owner_name_uniq')]
        verbose_name = 'árvore de etiquetas'
        verbose_name_plural = 'árvores de etiquetas'

    def __str__(self):
        return self.name


class LabelTreeRelation(models.Model):
    tree = models.ForeignKey(LabelTree, on_delete=models.CASCADE, related_name='relations')
    source_label = models.ForeignKey(Label, on_delete=models.CASCADE, related_name='tree_source_relations')
    related_label = models.ForeignKey(Label, on_delete=models.CASCADE, related_name='tree_related_relations')
    created_at = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        ordering = ['source_label__name', 'related_label__name', 'id']
        constraints = [
            models.UniqueConstraint(
                fields=['tree', 'source_label', 'related_label'], name='timetrack_tree_relation_uniq',
            ),
            models.CheckConstraint(
                condition=~Q(source_label=models.F('related_label')), name='timetrack_tree_no_self_relation',
            ),
        ]
        verbose_name = 'relação de etiquetas'
        verbose_name_plural = 'relações de etiquetas'

    def __str__(self):
        return f'{self.source_label} → {self.related_label}'

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.source_label_id and self.related_label_id and self.tree_id:
            if self.source_label_id == self.related_label_id:
                raise ValidationError('Uma etiqueta não pode se relacionar consigo mesma.')
            graph = {}
            for source, target in LabelTreeRelation.objects.filter(tree_id=self.tree_id).exclude(pk=self.pk).values_list('source_label_id', 'related_label_id'):
                graph.setdefault(source, set()).add(target)
            pending, visited = [self.related_label_id], set()
            while pending:
                node = pending.pop()
                if node == self.source_label_id:
                    raise ValidationError('Esta relação criaria um ciclo na árvore.')
                if node not in visited:
                    visited.add(node)
                    pending.extend(graph.get(node, ()))


class TimeEntry(models.Model):
    class Status(models.TextChoices):
        RUNNING = 'running', 'Running'
        PAUSED = 'paused', 'Paused'
        COMPLETED = 'completed', 'Completed'

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='timetrack_entries')
    description = models.TextField()
    notes = models.TextField(blank=True)
    occurred_on = models.DateField(default=timezone.localdate)
    duration_seconds = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.COMPLETED)
    timer_started_at = models.DateTimeField(blank=True, null=True)
    labels = models.ManyToManyField(Label, blank=True, related_name='time_entries', verbose_name='etiquetas')
    concepts = models.ManyToManyField(
        Concept, blank=True, related_name='time_entries', verbose_name='conceitos escolhidos',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-occurred_on', '-created_at', '-id']
        constraints = [
            models.CheckConstraint(condition=Q(duration_seconds__gte=0), name='timetrack_entry_duration_nonnegative'),
        ]

    def __str__(self):
        return self.description[:80]

    def current_duration_seconds(self, now=None):
        duration = self.duration_seconds
        if self.status == self.Status.RUNNING and self.timer_started_at:
            now = now or timezone.now()
            duration += max(0, int((now - self.timer_started_at).total_seconds()))
        return duration


class Record(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='timetrack_records')
    content = models.TextField()
    occurred_on = models.DateField(default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-occurred_on', '-created_at', '-id']

    def __str__(self):
        return self.content[:80]
