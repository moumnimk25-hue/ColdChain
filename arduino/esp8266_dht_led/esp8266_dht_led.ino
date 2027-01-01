/*
 TP IoT - DHT11 + ESP8266 + LED via MQTT
 Bibliotheques Arduino IDE: ESP8266 board support, DHT sensor library, PubSubClient.
 Brancher DHT11 (signal) sur D1 et LED + resistance (~220-330 ohms) sur D2.
 Utiliser alimentation 3.3 V pour le module selon ses specifications.
 IMPORTANT: le capteur DHT11 de demo ne remplace pas une sonde de chaine du froid certifiee.
*/
#include <ESP8266WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include "secrets.h"

#define DHTPIN D1
#define LEDPIN D2
#define DHTTYPE DHT11

const char* DEVICE_ID = "esp8266-001";
const char* TOPIC_MEASUREMENTS = "sensors/esp8266-001/dht11";
const char* TOPIC_LED_COMMAND = "devices/esp8266-001/cmd/led";
const char* TOPIC_LED_STATE = "devices/esp8266-001/state/led";
const unsigned long MEASUREMENT_INTERVAL_MS = 10000UL;
const unsigned long RECONNECT_INTERVAL_MS = 5000UL;

DHT dht(DHTPIN, DHTTYPE);
WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
unsigned long lastMeasurementAt = 0;
unsigned long lastReconnectAttemptAt = 0;
bool firstMeasurement = true;

void appliquerCommandeLED(const String& commande) {
  if (commande == "ON") {
    digitalWrite(LEDPIN, HIGH);
    mqttClient.publish(TOPIC_LED_STATE, "ON", true);
    Serial.println("LED ON");
  } else if (commande == "OFF") {
    digitalWrite(LEDPIN, LOW);
    mqttClient.publish(TOPIC_LED_STATE, "OFF", true);
    Serial.println("LED OFF");
  }
}

void recevoirMessageMQTT(char* topic, byte* payload, unsigned int length) {
  String commande;
  for (unsigned int i = 0; i < length; i++) {
    commande += static_cast<char>(payload[i]);
  }
  commande.trim();
  if (String(topic) == TOPIC_LED_COMMAND) {
    appliquerCommandeLED(commande);
  }
}

void connecterWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connexion Wi-Fi");
  for (int i = 0; i < 30 && WiFi.status() != WL_CONNECTED; i++) {
    delay(500);
    Serial.print('.');
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("\nWi-Fi connecte, IP: ");
    Serial.println(WiFi.localIP());
  } else {
    Serial.println("\nWi-Fi indisponible (nouvel essai plus tard)");
  }
}

bool connecterMQTT() {
  if (WiFi.status() != WL_CONNECTED) return false;
  if (mqttClient.connected()) return true;
  String identifiant = "esp8266-coldchain-" + String(ESP.getChipId(), HEX);
  bool resultat;
  if (strlen(MQTT_USERNAME) > 0) {
    resultat = mqttClient.connect(identifiant.c_str(), MQTT_USERNAME, MQTT_PASSWORD);
  } else {
    resultat = mqttClient.connect(identifiant.c_str());
  }
  if (resultat) {
    mqttClient.subscribe(TOPIC_LED_COMMAND, 1);
    Serial.println("MQTT connecte, attente commandes LED");
  } else {
    Serial.print("Echec MQTT, code ");
    Serial.println(mqttClient.state());
  }
  return resultat;
}

void publierMesureDHT11() {
  if (!mqttClient.connected()) return;
  float temperature = dht.readTemperature();
  float humidite = dht.readHumidity();
  if (isnan(temperature) || isnan(humidite)) {
    Serial.println("Erreur de lecture DHT11");
    return;
  }
  String json = "{\"temperature\":" + String(temperature, 1)
              + ",\"humidity\":" + String(humidite, 1) + "}";
  if (mqttClient.publish(TOPIC_MEASUREMENTS, json.c_str())) {
    Serial.print("Mesure publiee: ");
    Serial.println(json);
  } else {
    Serial.println("Echec publication de la mesure");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LEDPIN, OUTPUT);
  digitalWrite(LEDPIN, LOW);
  dht.begin();
  connecterWifi();
  mqttClient.setServer(MQTT_SERVER_IP, MQTT_SERVER_PORT);
  mqttClient.setCallback(recevoirMessageMQTT);
  mqttClient.setKeepAlive(60);
  lastMeasurementAt = millis();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    if (millis() - lastReconnectAttemptAt >= RECONNECT_INTERVAL_MS) {
      lastReconnectAttemptAt = millis();
      connecterWifi();
    }
    delay(25);
    return;
  }
  if (!mqttClient.connected()) {
    if (millis() - lastReconnectAttemptAt >= RECONNECT_INTERVAL_MS || lastReconnectAttemptAt == 0) {
      lastReconnectAttemptAt = millis();
      connecterMQTT();
    }
  }
  mqttClient.loop(); // Maintient MQTT actif entre les mesures de 20 min.
  if (mqttClient.connected() &&
      (firstMeasurement || millis() - lastMeasurementAt >= MEASUREMENT_INTERVAL_MS)) {
    firstMeasurement = false;
    lastMeasurementAt = millis();
    publierMesureDHT11();
  }
  delay(25);
}
