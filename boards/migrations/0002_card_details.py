from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('boards', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='CardChecklist',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(default='Checklist', max_length=120, verbose_name='título')),
                ('position', models.PositiveIntegerField(default=0, verbose_name='posição')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criada em')),
                ('card', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='checklists', to='boards.card')),
            ],
            options={'verbose_name': 'checklist', 'verbose_name_plural': 'checklists', 'ordering': ['position', 'id']},
        ),
        migrations.CreateModel(
            name='CardComment',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.TextField(verbose_name='comentário')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criado em')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='atualizado em')),
                ('card', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='comments', to='boards.card')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='board_card_comments', to=settings.AUTH_USER_MODEL)),
            ],
            options={'verbose_name': 'comentário', 'verbose_name_plural': 'comentários', 'ordering': ['-created_at', '-id']},
        ),
        migrations.CreateModel(
            name='CardAttachment',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('file', models.FileField(upload_to='boards/attachments/%Y/%m/', verbose_name='arquivo')),
                ('original_name', models.CharField(max_length=255, verbose_name='nome original')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True, verbose_name='enviado em')),
                ('card', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='boards.card')),
                ('user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='board_card_attachments', to=settings.AUTH_USER_MODEL)),
            ],
            options={'verbose_name': 'anexo', 'verbose_name_plural': 'anexos', 'ordering': ['-uploaded_at', '-id']},
        ),
        migrations.CreateModel(
            name='CardChecklistItem',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('text', models.CharField(max_length=500, verbose_name='texto')),
                ('due_date', models.DateField(blank=True, null=True, verbose_name='prazo')),
                ('is_completed', models.BooleanField(default=False, verbose_name='concluído')),
                ('position', models.PositiveIntegerField(default=0, verbose_name='posição')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criado em')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='atualizado em')),
                ('checklist', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='boards.cardchecklist')),
            ],
            options={'verbose_name': 'item da checklist', 'verbose_name_plural': 'itens da checklist', 'ordering': ['position', 'id']},
        ),
        migrations.CreateModel(
            name='CardActivity',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('activity_type', models.CharField(choices=[('created', 'criou o cartão'), ('moved', 'moveu o cartão'), ('due_date_set', 'alterou a data de entrega'), ('checklist_added', 'adicionou uma checklist'), ('commented', 'comentou no cartão'), ('attachment_added', 'adicionou um anexo')], max_length=32, verbose_name='tipo')),
                ('details', models.CharField(blank=True, max_length=255, verbose_name='detalhes')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criada em')),
                ('card', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='activities', to='boards.card')),
                ('from_list', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='card_activity_from', to='boards.boardlist')),
                ('to_list', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='card_activity_to', to='boards.boardlist')),
                ('user', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='board_card_activities', to=settings.AUTH_USER_MODEL)),
            ],
            options={'verbose_name': 'atividade do cartão', 'verbose_name_plural': 'atividades do cartão', 'ordering': ['-created_at', '-id']},
        ),
    ]
