"""Connecteurs MQTT ; ne pas demarrer un subscriber dans runserver (risque double)."""
import json
import logging
import paho.mqtt.client as mqtt
from django.conf import settings

logger = logging.getLogger(__name__)


def creer_client(client_id):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
    if settings.MQTT_USERNAME:
        client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)
    return client


def publier_commande_led(etat):
    """Publication courte attendue par le microcontroleur."""
    if etat not in ('ON', 'OFF'):
        raise ValueError('Commande LED incorrecte')
    client = creer_client('django-led-publisher')
    try:
        client.connect(settings.MQTT_HOST, settings.MQTT_PORT, 20)
        client.loop_start()
        topic = f'devices/{settings.MQTT_DEVICE_ID}/cmd/led'
        resultat = client.publish(topic, etat, qos=1)
        resultat.wait_for_publish(timeout=5)
        if not resultat.is_published():
            raise ConnectionError('Publication MQTT non confirmee')
        logger.info('Commande LED publiee sur %s : %s', topic, etat)
    finally:
        client.disconnect()
        client.loop_stop()


def decoder_message(payload):
    data = json.loads(payload.decode('utf-8'))
    if not isinstance(data, dict):
        raise ValueError('Le payload MQTT doit etre un objet JSON')
    temperature = data.get('temperature', data.get('temp'))
    humidite = data.get('humidity', data.get('hum'))
    if temperature is None or humidite is None:
        raise ValueError('temperature et humidity sont obligatoires')
    return temperature, humidite
