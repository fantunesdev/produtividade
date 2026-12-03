from django.db import migrations, models


def migrate_time_entry_tags(apps, schema_editor):
    alias = schema_editor.connection.alias
    Label = apps.get_model('common', 'Label')
    Tag = apps.get_model('timetrack', 'Tag')
    TimeEntry = apps.get_model('timetrack', 'TimeEntry')
    old_relations = TimeEntry.legacy_tags.through
    new_relations = TimeEntry.labels.through

    labels_by_owner_and_name = {}
    tag_to_label = {}
    for tag in Tag.objects.using(alias).order_by('pk'):
        key = (tag.user_id, tag.name.strip().casefold())
        label = labels_by_owner_and_name.get(key)
        if label is None:
            label = Label.objects.using(alias).filter(
                owner_id=tag.user_id,
                name__iexact=tag.name.strip(),
            ).first()
            if label is None:
                label = Label.objects.using(alias).create(owner_id=tag.user_id, name=tag.name.strip())
            labels_by_owner_and_name[key] = label
        tag_to_label[tag.pk] = label.pk

    for entry_id, tag_id in old_relations.objects.using(alias).values_list('timeentry_id', 'tag_id'):
        label_id = tag_to_label.get(tag_id)
        if label_id:
            new_relations.objects.using(alias).get_or_create(timeentry_id=entry_id, label_id=label_id)


def restore_time_entry_tags(apps, schema_editor):
    alias = schema_editor.connection.alias
    Tag = apps.get_model('timetrack', 'Tag')
    TimeEntry = apps.get_model('timetrack', 'TimeEntry')
    old_relations = TimeEntry.legacy_tags.through

    for entry in TimeEntry.objects.using(alias).prefetch_related('labels').iterator():
        for label in entry.labels.all():
            tag, _ = Tag.objects.using(alias).get_or_create(
                user_id=entry.user_id,
                name=label.name,
            )
            old_relations.objects.using(alias).get_or_create(timeentry_id=entry.pk, tag_id=tag.pk)


class Migration(migrations.Migration):
    dependencies = [
        ('boards', '0006_shared_labels'),
        ('common', '0001_initial'),
        ('timetrack', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(model_name='timeentry', old_name='tags', new_name='legacy_tags'),
        migrations.AddField(
            model_name='timeentry',
            name='labels',
            field=models.ManyToManyField(
                blank=True, related_name='time_entries', to='common.label', verbose_name='etiquetas',
            ),
        ),
        migrations.RunPython(migrate_time_entry_tags, restore_time_entry_tags),
        migrations.RemoveField(model_name='timeentry', name='legacy_tags'),
        migrations.DeleteModel(name='Tag'),
    ]
