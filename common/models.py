from django.conf import settings
from django.db import models


class Label(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='labels',
        verbose_name='proprietário',
    )
    name = models.CharField('nome', max_length=80)
    is_active = models.BooleanField('ativa', default=True)
    created_at = models.DateTimeField('criada em', auto_now_add=True)

    class Meta:
        ordering = ['name', 'id']
        verbose_name = 'etiqueta'
        verbose_name_plural = 'etiquetas'

    def __str__(self):
        return self.name
