# Migration initiale complete : aucun makemigrations necessaire pour demarrer.
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name='ParametresFroid',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom_refrigerateur', models.CharField(default='Réfrigérateur RF-001', max_length=80)),
                ('temperature_min', models.FloatField(default=2)),
                ('temperature_max', models.FloatField(default=8)),
                ('interval_minutes', models.PositiveIntegerField(default=20)),
            ],
            options={'verbose_name': 'Paramètres du réfrigérateur', 'verbose_name_plural': 'Paramètres du réfrigérateur'},
        ),
        migrations.CreateModel(
            name='Dht11',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('temp', models.FloatField()),
                ('hum', models.FloatField()),
                ('dt', models.DateTimeField(default=django.utils.timezone.now)),
                ('source', models.CharField(default='mqtt', max_length=20)),
            ],
            options={'verbose_name': 'Mesure DHT11', 'verbose_name_plural': 'Mesures DHT11', 'ordering': ['-dt']},
        ),
        migrations.CreateModel(
            name='Incident',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('debut', models.DateTimeField()),
                ('fin', models.DateTimeField(blank=True, null=True)),
                ('en_cours', models.BooleanField(default=True)),
                ('temperature_min', models.FloatField()),
                ('temperature_max', models.FloatField()),
                ('compteur_anomalies', models.PositiveIntegerField(default=1)),
                ('ack1', models.BooleanField(default=False)),
                ('ack2', models.BooleanField(default=False)),
                ('ack3', models.BooleanField(default=False)),
                ('message1', models.TextField(blank=True)),
                ('message2', models.TextField(blank=True)),
                ('message3', models.TextField(blank=True)),
                ('ack1_date', models.DateTimeField(blank=True, null=True)),
                ('ack2_date', models.DateTimeField(blank=True, null=True)),
                ('ack3_date', models.DateTimeField(blank=True, null=True)),
                ('duree', models.DurationField(blank=True, null=True)),
            ],
            options={'verbose_name': 'Incident', 'verbose_name_plural': 'Incidents', 'ordering': ['-debut']},
        ),
        migrations.CreateModel(
            name='Operateur',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(choices=[('TECH', 'Technical Fridge Manager'), ('MANAGER', 'Fridge Manager'), ('CEO', 'CEO')], max_length=10, unique=True)),
                ('telephone', models.CharField(blank=True, max_length=25)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='CommandeLed',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('etat', models.CharField(choices=[('ON', 'Allumer'), ('OFF', 'Eteindre')], max_length=3)),
                ('date', models.DateTimeField(default=django.utils.timezone.now)),
                ('publiee', models.BooleanField(default=False)),
                ('auteur', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-date']},
        ),
    ]
