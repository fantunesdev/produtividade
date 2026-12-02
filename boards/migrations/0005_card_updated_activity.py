from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('boards', '0004_custom_label_colors'),
    ]

    operations = [
        migrations.AlterField(
            model_name='cardactivity',
            name='activity_type',
            field=models.CharField(
                choices=[
                    ('created', 'criou o cartão'),
                    ('moved', 'moveu o cartão'),
                    ('updated', 'editou o cartão'),
                    ('due_date_set', 'alterou a data de entrega'),
                    ('checklist_added', 'adicionou uma checklist'),
                    ('commented', 'comentou no cartão'),
                    ('attachment_added', 'adicionou um anexo'),
                ],
                max_length=32,
                verbose_name='tipo',
            ),
        ),
    ]
