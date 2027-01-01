import logging
from django.core.management.base import BaseCommand
from django.conf import settings
from django.db import close_old_connections
from DHT.mqtt import creer_client, decoder_message
from DHT.services import enregistrer_mesure

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Ecoute MQTT et stocke les temperatures DHT11 dans Django/SQLite.'

    def handle(self, *args, **options):
        client = creer_client('django-coldchain-subscriber')

        def quand_connecte(client, userdata, flags, reason_code, properties):
            if reason_code.is_failure:
                self.stderr.write(f'MQTT : connexion refusee : {reason_code}')
                return
            client.subscribe('sensors/+/dht11', qos=1)
            self.stdout.write(self.style.SUCCESS('MQTT connecte — abonnement sensors/+/dht11'))

        def quand_message(client, userdata, message):
            close_old_connections()
            try:
                temp, hum = decoder_message(message.payload)
                mesure = enregistrer_mesure(temp, hum, source='mqtt')
                self.stdout.write(f'Mesure #{mesure.pk} : {mesure.temp:.1f} °C, {mesure.hum:.1f} % ({message.topic})')
            except Exception as erreur:
                logger.exception('Message MQTT invalide sur %s', message.topic)
                self.stderr.write(f'Message ignore sur {message.topic} : {erreur}')

            finally:
                close_old_connections()

        def attendre(client, userdata):
            self.stderr.write('MQTT en attente de Mosquitto. Nouvel essai automatique ; site disponible.')

        client.on_connect_fail = attendre
        client.on_connect = quand_connecte
        client.on_message = quand_message
        try:
            self.stdout.write(f'Connexion MQTT a {settings.MQTT_HOST}:{settings.MQTT_PORT}...')
            client.reconnect_delay_set(min_delay=3, max_delay=45)
            client.connect_async(settings.MQTT_HOST, settings.MQTT_PORT, 60)
            client.loop_forever(retry_first_connection=True)
        except KeyboardInterrupt:
            self.stdout.write('Arret du subscriber.')
        except OSError as erreur:
            self.stderr.write(f'Broker inaccessible : {erreur}. Demarrez Mosquitto.')
        finally:
            try:
                client.disconnect()
            except OSError:
                pass
