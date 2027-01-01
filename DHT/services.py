"""Point d'entree unique des mesures HTTP, MQTT et simulation."""
import math
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from .models import Dht11, Incident, ParametresFroid
from .notifications import notifier_nouvel_incident


def verifier_mesure(temperature, humidite):
    temp = float(temperature)
    hum = float(humidite)
    if not math.isfinite(temp) or not -40 <= temp <= 80:
        raise ValueError('Temperature invalide : -40 a 80 °C.')
    if not math.isfinite(hum) or not 0 <= hum <= 100:
        raise ValueError('Humidite invalide : 0 a 100 %.')
    return temp, hum


def traiter_mesure(mesure):
    """Cree ou met a jour un incident ; une mesure normale le cloture."""
    temp = mesure.temp
    incident = Incident.objects.select_for_update().filter(en_cours=True).first()
    parametres = ParametresFroid.obtenir()
    anormal = temp < parametres.temperature_min or temp > parametres.temperature_max
    if anormal:
        if incident is None:
            nouveau = Incident.objects.create(debut=mesure.dt, temperature_min=temp,
                                              temperature_max=temp, compteur_anomalies=1)
            transaction.on_commit(lambda incident_id=nouveau.pk: notifier_nouvel_incident(Incident.objects.get(pk=incident_id)))
            return nouveau
        incident.temperature_min = min(incident.temperature_min, temp)
        incident.temperature_max = max(incident.temperature_max, temp)
        incident.compteur_anomalies += 1
        incident.save(update_fields=['temperature_min', 'temperature_max', 'compteur_anomalies'])
        return incident
    if incident is not None:
        incident.cloturer(mesure.dt)
    return incident


@transaction.atomic
def enregistrer_mesure(temperature, humidite, source='mqtt'):
    temp, hum = verifier_mesure(temperature, humidite)
    mesure = Dht11.objects.create(temp=temp, hum=hum, dt=timezone.now(), source=source[:20])
    traiter_mesure(mesure)
    return mesure


def role_visible(incident, role):
    return {'TECH': incident.compteur_anomalies >= 1,
            'MANAGER': incident.compteur_anomalies > 3,
            'CEO': incident.compteur_anomalies > 6}.get(role, False)
