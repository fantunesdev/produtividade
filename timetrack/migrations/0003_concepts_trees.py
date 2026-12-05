import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('common', '0001_initial'),
        ('timetrack', '0002_shared_labels'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Concept',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, verbose_name='nome')),
                ('description', models.TextField(blank=True, verbose_name='descrição')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criado em')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='atualizado em')),
                ('owner', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='timetrack_concepts', to=settings.AUTH_USER_MODEL, verbose_name='proprietário')),
            ],
            options={'verbose_name': 'conceito', 'verbose_name_plural': 'conceitos', 'ordering': ['name', 'id']},
        ),
        migrations.CreateModel(
            name='LabelTree',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=120, verbose_name='nome')),
                ('description', models.TextField(blank=True, verbose_name='descrição')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criada em')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='atualizada em')),
                ('owner', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='timetrack_label_trees', to=settings.AUTH_USER_MODEL, verbose_name='proprietário')),
            ],
            options={'verbose_name': 'árvore de etiquetas', 'verbose_name_plural': 'árvores de etiquetas', 'ordering': ['name', 'id']},
        ),
        migrations.CreateModel(
            name='ConceptLabel',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criada em')),
                ('concept', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='label_links', to='timetrack.concept')),
                ('label', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='concept_links', to='common.label')),
            ],
            options={'ordering': ['label__name', 'id']},
        ),
        migrations.CreateModel(
            name='LabelTreeRelation',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criada em')),
                ('related_label', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tree_related_relations', to='common.label')),
                ('source_label', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tree_source_relations', to='common.label')),
                ('tree', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='relations', to='timetrack.labeltree')),
            ],
            options={'verbose_name': 'relação de etiquetas', 'verbose_name_plural': 'relações de etiquetas', 'ordering': ['source_label__name', 'related_label__name', 'id']},
        ),
        migrations.AddField(
            model_name='concept', name='labels',
            field=models.ManyToManyField(blank=True, related_name='concepts', through='timetrack.ConceptLabel', to='common.label', verbose_name='etiquetas abrangentes'),
        ),
        migrations.AddField(
            model_name='timeentry', name='concepts',
            field=models.ManyToManyField(blank=True, related_name='time_entries', to='timetrack.concept', verbose_name='conceitos escolhidos'),
        ),
        migrations.AddConstraint(
            model_name='concept', constraint=models.UniqueConstraint(fields=('owner', 'name'), name='timetrack_concept_owner_name_uniq'),
        ),
        migrations.AddConstraint(
            model_name='labeltree', constraint=models.UniqueConstraint(fields=('owner', 'name'), name='timetrack_tree_owner_name_uniq'),
        ),
        migrations.AddConstraint(
            model_name='conceptlabel', constraint=models.UniqueConstraint(fields=('concept', 'label'), name='timetrack_concept_label_uniq'),
        ),
        migrations.AddConstraint(
            model_name='labeltreerelation', constraint=models.UniqueConstraint(fields=('tree', 'source_label', 'related_label'), name='timetrack_tree_relation_uniq'),
        ),
        migrations.AddConstraint(
            model_name='labeltreerelation', constraint=models.CheckConstraint(condition=~models.Q(source_label=models.F('related_label')), name='timetrack_tree_no_self_relation'),
        ),
    ]
