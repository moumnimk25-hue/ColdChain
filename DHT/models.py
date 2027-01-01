"""Un refrigerateur, trois profils, des mesures et des incidents historises."""
from django.conf import settings
from django.db import models
from django.utils import timezone


class ParametresFroid(models.Model):
    """Configuration modifiable depuis /admin/ (une seule ligne, pk=1)."""
    nom_refrigerateur = models.CharField(max_length=80, default='Réfrigérateur RF-001')
    temperature_min = models.FloatField(default=2)
    temperature_max = models.FloatField(default=8)
    interval_minutes = models.PositiveIntegerField(default=20)

    @classmethod
    def obtenir(cls):
        config, _ = cls.objects.get_or_create(pk=1, defaults={
            'temperature_min': settings.COLDCHAIN_MIN_TEMP,
            'temperature_max': settings.COLDCHAIN_MAX_TEMP,
        })
        return config

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.temperature_min >= self.temperature_max:
            raise ValidationError('La température minimale doit être inférieure à la maximale.')
        if self.interval_minutes < 1:
            raise ValidationError('L intervalle doit être supérieur à 0.')

    class Meta:
        verbose_name = 'Paramètres du réfrigérateur'
        verbose_name_plural = 'Paramètres du réfrigérateur'

    def __str__(self):
        return self.nom_refrigerateur


class Dht11(models.Model):
    temp = models.FloatField()
    hum = models.FloatField()
    dt = models.DateTimeField(default=timezone.now)
    source = models.CharField(max_length=20, default='mqtt')

    class Meta:
        ordering = ['-dt']
        verbose_name = 'Mesure DHT11'
        verbose_name_plural = 'Mesures DHT11'

    def __str__(self):
        return f'{self.temp} °C | {self.hum} % | {self.dt:%d/%m/%Y %H:%M}'


class Incident(models.Model):
    debut = models.DateTimeField()
    fin = models.DateTimeField(null=True, blank=True)
    en_cours = models.BooleanField(default=True)
    temperature_min = models.FloatField()
    temperature_max = models.FloatField()
    compteur_anomalies = models.PositiveIntegerField(default=1)
    ack1 = models.BooleanField(default=False)
    ack2 = models.BooleanField(default=False)
    ack3 = models.BooleanField(default=False)
    message1 = models.TextField(blank=True)
    message2 = models.TextField(blank=True)
    message3 = models.TextField(blank=True)
    ack1_date = models.DateTimeField(null=True, blank=True)
    ack2_date = models.DateTimeField(null=True, blank=True)
    ack3_date = models.DateTimeField(null=True, blank=True)
    duree = models.DurationField(null=True, blank=True)

    class Meta:
        ordering = ['-debut']
        verbose_name = 'Incident'
        verbose_name_plural = 'Incidents'

    def cloturer(self, instant=None):
        if self.en_cours:
            self.fin = instant or timezone.now()
            self.duree = self.fin - self.debut
            self.en_cours = False
            self.save(update_fields=['fin', 'duree', 'en_cours'])

    @property
    def duree_minutes(self):
        if self.duree is not None:
            return int(self.duree.total_seconds() // 60)
        return max(0, int((timezone.now() - self.debut).total_seconds() // 60))

    def __str__(self):
        return f'Incident #{self.pk} ({"Ouvert" if self.en_cours else "Archive"})'


class Operateur(models.Model):
    class Role(models.TextChoices):
        TECH = 'TECH', 'Technical Fridge Manager'
        MANAGER = 'MANAGER', 'Fridge Manager'
        CEO = 'CEO', 'CEO'

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=Role.choices, unique=True)
    telephone = models.CharField(max_length=25, blank=True)
    # Aucun token Telegram personnel n'est necessaire pour ce TP local.

    def __str__(self):
        return f'{self.user.username} — {self.get_role_display()}'


class CommandeLed(models.Model):
    ETATS = [('ON', 'Allumer'), ('OFF', 'Eteindre')]
    etat = models.CharField(max_length=3, choices=ETATS)
    date = models.DateTimeField(default=timezone.now)
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    publiee = models.BooleanField(default=False)

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f'LED {self.etat} le {self.date:%d/%m %H:%M}'
