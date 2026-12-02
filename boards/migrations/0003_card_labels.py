from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [('boards', '0002_card_details')]

    operations = [
        migrations.CreateModel(
            name='CardLabel',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(blank=True, max_length=80, verbose_name='nome')),
                ('color', models.CharField(choices=[('#61BD4F', 'Verde'), ('#F2D600', 'Amarelo'), ('#FF9F1A', 'Laranja'), ('#EB5A46', 'Vermelho'), ('#C377E0', 'Roxo'), ('#0079BF', 'Azul'), ('#00C2E0', 'Ciano'), ('#51E898', 'Menta'), ('#344563', 'Azul-escuro'), ('#B3BAC5', 'Cinza')], default='#61BD4F', max_length=7, verbose_name='cor')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='criada em')),
                ('board', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='labels', to='boards.board')),
            ],
            options={'verbose_name': 'etiqueta', 'verbose_name_plural': 'etiquetas', 'ordering': ['name', 'id']},
        ),
        migrations.AddField(
            model_name='card',
            name='labels',
            field=models.ManyToManyField(blank=True, related_name='cards', to='boards.cardlabel', verbose_name='etiquetas'),
        ),
    ]
