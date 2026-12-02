import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('boards', '0003_card_labels')]

    operations = [
        migrations.AlterField(
            model_name='cardlabel',
            name='color',
            field=models.CharField(
                default='#61BD4F',
                max_length=7,
                validators=[django.core.validators.RegexValidator(
                    regex='^#[0-9A-Fa-f]{6}$',
                    message='Informe uma cor hexadecimal no formato #RRGGBB.',
                )],
                verbose_name='cor',
            ),
        ),
    ]
