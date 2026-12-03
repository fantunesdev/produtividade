import django.core.validators
import django.db.models.deletion
from django.db import migrations, models


def migrate_card_labels(apps, schema_editor):
    alias = schema_editor.connection.alias
    Board = apps.get_model('boards', 'Board')
    BoardLabel = apps.get_model('boards', 'BoardLabel')
    Card = apps.get_model('boards', 'Card')
    CardLabel = apps.get_model('boards', 'CardLabel')
    Label = apps.get_model('common', 'Label')
    card_labels = Card.labels.through
    legacy_labels = Card.legacy_labels.through

    label_map = {}
    shared_labels = {}
    for old_label in CardLabel.objects.using(alias).select_related('board').order_by('pk'):
        owner_id = Board.objects.using(alias).get(pk=old_label.board_id).user_id
        normalized_name = old_label.name.strip().casefold()
        key = (owner_id, normalized_name) if normalized_name else (owner_id, f'blank:{old_label.pk}')
        label = shared_labels.get(key)
        if label is None:
            label = Label.objects.using(alias).create(owner_id=owner_id, name=old_label.name.strip())
            shared_labels[key] = label
        label_map[old_label.pk] = label.pk
        BoardLabel.objects.using(alias).get_or_create(
            board_id=old_label.board_id,
            label_id=label.pk,
            defaults={'color': old_label.color},
        )

    for card_id, old_label_id in legacy_labels.objects.using(alias).values_list('card_id', 'cardlabel_id'):
        new_label_id = label_map.get(old_label_id)
        if new_label_id:
            card_labels.objects.using(alias).get_or_create(card_id=card_id, label_id=new_label_id)


def restore_card_labels(apps, schema_editor):
    alias = schema_editor.connection.alias
    BoardLabel = apps.get_model('boards', 'BoardLabel')
    Card = apps.get_model('boards', 'Card')
    CardLabel = apps.get_model('boards', 'CardLabel')
    legacy_labels = Card.legacy_labels.through

    old_label_map = {}
    for link in BoardLabel.objects.using(alias).select_related('label').order_by('pk'):
        old_label = CardLabel.objects.using(alias).create(
            board_id=link.board_id,
            name=link.label.name,
            color=link.color,
        )
        old_label_map[(link.board_id, link.label_id)] = old_label.pk

    for card in Card.objects.using(alias).select_related('board_list'):
        for label_id in card.labels.values_list('pk', flat=True):
            old_label_id = old_label_map.get((card.board_list.board_id, label_id))
            if old_label_id:
                legacy_labels.objects.using(alias).get_or_create(
                    card_id=card.pk,
                    cardlabel_id=old_label_id,
                )


class Migration(migrations.Migration):
    dependencies = [
        ('boards', '0005_card_updated_activity'),
        ('common', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='BoardLabel',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('color', models.CharField(
                    default='#61BD4F', max_length=7,
                    validators=[django.core.validators.RegexValidator(
                        message='Informe uma cor hexadecimal no formato #RRGGBB.',
                        regex='^#[0-9A-Fa-f]{6}$',
                    )],
                    verbose_name='cor',
                )),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criada em')),
                ('board', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='label_links', to='boards.board',
                )),
                ('label', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='board_links', to='common.label',
                )),
            ],
            options={'ordering': ['label__name', 'id']},
        ),
        migrations.AddField(
            model_name='board',
            name='labels',
            field=models.ManyToManyField(
                blank=True, related_name='boards', through='boards.BoardLabel', to='common.label',
            ),
        ),
        migrations.RenameField(model_name='card', old_name='labels', new_name='legacy_labels'),
        migrations.AddField(
            model_name='card',
            name='labels',
            field=models.ManyToManyField(
                blank=True, related_name='cards', to='common.label', verbose_name='etiquetas',
            ),
        ),
        migrations.RunPython(migrate_card_labels, restore_card_labels),
        migrations.RemoveField(model_name='card', name='legacy_labels'),
        migrations.DeleteModel(name='CardLabel'),
        migrations.AddConstraint(
            model_name='boardlabel',
            constraint=models.UniqueConstraint(fields=('board', 'label'), name='board_label_link_uniq'),
        ),
    ]
