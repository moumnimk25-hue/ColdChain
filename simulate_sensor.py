"""Envoi d'une mesure MQTT de test (sans ESP8266), via Mosquitto."""
import argparse
import json
from pathlib import Path
from dotenv import load_dotenv
import os
import paho.mqtt.client as mqtt

load_dotenv(Path(__file__).with_name('.env'))
parser = argparse.ArgumentParser(description='Publie une mesure DHT11 simulée sur MQTT.')
parser.add_argument('--temperature', '-t', type=float, default=9.0)
parser.add_argument('--humidity', '-u', type=float, default=55.0)
parser.add_argument('--topic', default='sensors/test/dht11')
args = parser.parse_args()
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
if os.getenv('MQTT_USERNAME'):
    client.username_pw_set(os.getenv('MQTT_USERNAME'), os.getenv('MQTT_PASSWORD', ''))
client.connect(os.getenv('MQTT_HOST', '127.0.0.1'), int(os.getenv('MQTT_PORT', '1883')), 30)
client.loop_start()
try:
    payload = json.dumps({'temperature': args.temperature, 'humidity': args.humidity})
    info = client.publish(args.topic, payload, qos=1)
    info.wait_for_publish(timeout=5)
    if not info.is_published():
        raise RuntimeError('Publication non confirmee')
    print(f'Publication sur {args.topic}: {payload}')
finally:
    client.disconnect()
    client.loop_stop()
