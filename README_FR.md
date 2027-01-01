# ColdChain Monitor — Projet IoT Django + ESP8266 + MQTT

**Projet pédagogique complet** inspiré des consignes transmises (surveillance de chaîne du froid, incidents, profils, archivage et broker Mosquitto). Cette version a été **reconstruite de manière autonome** : elle ne remplace pas les dossiers `Etape1...Etape4` ni le ZIP exact de l'enseignant, qui peuvent contenir d'autres choix d'implémentation.

## Ce qui est fourni

- Django, Django REST Framework et SQLite ; dashboard web responsive en HTML/CSS/JavaScript, graphique Canvas sans CDN.
- Réception DHT11 par API HTTP (`/api/post`) **ou** MQTT (`sensors/+/dht11`).
- Mesures de température/humidité, graphique et historique des dernières 24 h, rafraîchissement de la page toutes les 15 secondes.
- Détection hors plage **2 à 8 °C inclus**, ouverture et clôture automatiques d'incidents (un réfrigérateur).
- Modèles `Dht11`, `Incident`, `Operateur`, `ParametresFroid`, `CommandeLed` ; migrations initiales incluses.
- Rôles `TECH`, `MANAGER`, `CEO`, authentification et ACK indépendants, commentaires non modifiables après validation.
- Escalade : TECH dès la 1re anomalie, MANAGER à partir de la 4e, CEO à partir de la 7e.
- Historique des incidents, filtre dates, export CSV mesures et incidents, journal des commandes LED.
- Administration des paramètres : nom du réfrigérateur, seuils min/max et fréquence de lecture.
- LED via commandes MQTT `ON` / `OFF` ; programme Arduino complet ; simulation sans matériel.
- Notifications Gmail et Telegram déjà activées via la configuration locale fournie. Aucun import nécessaire.

> Pour un véritable système médical ou pharmaceutique, DHT11, MQTT anonyme et serveur Django de développement ne suffisent pas. Ceci est une démonstration pédagogique, pas un dispositif de surveillance certifié.

## 1. Démarrage sous Windows

**Extraire tout dans un dossier neuf puis double-cliquer sur DEMARRER.bat.** Python 3.12 ou 3.13 avec pip et une connexion Internet pour la première installation sont nécessaires. Aucun terminal PowerShell ni activation manuelle.

Le lanceur unique prépare l’environnement virtuel, les tables et profils, puis ouvre Django et lance l’abonné MQTT. Laisse la fenêtre ouverte. Une seule instance à la fois. N’ouvre pas un second abonné via le script manuel 3_MQTT.bat en parallèle.

**Première session :** connexion automatique locale pour le nouveau compte administrateur `admin`. Garde son mot de passe dans un endroit privé, il est affiché à sa création. Si la page ne s’ouvre pas automatiquement, visite http://127.0.0.1:8000/alertes/ et utilise ces identifiants. Les autres comptes de TP sont `tech`, `manager` et `ceo`. Les mots de passe sont générés localement au premier lancement, jamais dans cette archive. Pour réinitialiser le compte principal local, utilise MOT_DE_PASSE_OUBLIE.bat.

La base SQLite inclut déjà les schémas et les migrations, sans données personnelles, mesures ni comptes. Le nouveau démarrage conserve les comptes et l’historique si le dossier est réutilisé. Pour une base précédente, consulter [les informations de sauvegarde](docs/BASE_SQLITE.md).

- [Démarrage rapide](LIRE_EN_PREMIER.txt)
- [Recette et démo](docs/RECETTE.md)
- [SQLite et sauvegarde](docs/BASE_SQLITE.md)
- [Vérifications effectuées](docs/VERIFICATIONS.md)

Les commandes techniques décrites dans ce guide sont facultatives. Dans PowerShell, à la place de `python`, utilise si besoin `.\.venv\Scripts\python.exe` après le premier démarrage.

### Pages disponibles

| URL | Fonction |
| --- | --- |
| `/` | Dashboard avec cartes et graphes |
| `/api/dashboard/` | Alias du dashboard demandé dans le TP MQTT |
| `/login/` | Connexion |
| `/incidents/` | Liste d'incidents |
| `/incidents/1/` | Détail et ACK d'un incident |
| `/incident/archive/` | Archives et filtres date |
| `/latest/` | Dernière lecture JSON (connecté) |
| `/api/` ou `/api/get` | API GET des mesures (connecté) |
| `/api/post` | API POST capteur (démo locale) |
| `/api/status/` | Données JSON du dashboard (connecté) |
| `/alertes/` | Gmail et Telegram, administrateur sur le PC |
| `/admin/` | Administration Django |

Le lanceur standard sert Django uniquement sur le PC. La carte communique via le broker Mosquitto, pas via la page Web. Ne publie pas le serveur ni la configuration sur Internet.

**Compatibilité ancienne application** : les routes `/dht/api/get` et `/dht/api/post` restent disponibles.

## 2. Démonstration rapide sans Arduino ni Mosquitto

Ouvrez **un deuxième terminal** dans le dossier contenant `manage.py`, activez `.venv`, puis :

```powershell
python manage.py demo_measurements --silencieux
```

Cette commande crée la séquence : **5 → 9 → 10 → 12 → 1 → 6 °C** avec 55 % d'humidité. Rechargez le dashboard : les valeurs apparaissent et l'incident est archivé après retour à 6 °C. Chaque valeur est une nouvelle mesure, mais les horodatages de simulation sont rapprochés : la durée ne sera pas 60 minutes. Le rythme réel du matériel sera 20 minutes.

Pour tester l'escalade jusqu'au CEO :

```powershell
python manage.py demo_measurements --silencieux --temperatures 9 10 11 12 13 14 15
```

Puis connectez-vous successivement comme `tech`, `manager`, `ceo` pour faire les trois accusés de réception dans **Incidents**. Ensuite, pour clôturer :

```powershell
python manage.py demo_measurements --silencieux --temperatures 6
```

Remarque : la simulation reste enregistrée dans SQLite jusqu'à suppression locale volontaire. Aucun nouveau compte n'est créé pendant les simulations.

## 3. Installer Mosquitto — configuration locale sûre

1. Installer Mosquitto depuis https://mosquitto.org/download/ (Windows x64). Installer en tant que service et ajouter au PATH si disponible.
2. Pour **simulation sur le même PC uniquement**, utiliser l'exemple `mosquitto/mosquitto-local.conf` (listener `127.0.0.1:1883`). Ce mode ne permet pas de connexion par ESP8266 sur le Wi-Fi.
3. Si vous modifiez `C:\Program Files\mosquitto\mosquitto.conf`, faites une sauvegarde et exécutez l'éditeur avec droits administrateur. Vérifier qu'il n'y a pas deux directives `listener` incompatibles.
4. Dans un terminal **administrateur**, redémarrer le service si nécessaire :

```powershell
net stop mosquitto
net start mosquitto
netstat -an | findstr 1883
```

**Un broker anonyme sur `0.0.0.0:1883` accepte potentiellement toute machine pouvant accéder au port.** Le fichier `mosquitto-reseau-TP.conf` sert exclusivement à un TP sur un réseau local de confiance, isolé, avec règles de pare-feu adaptées. Ne jamais exposer ce port sur Internet ; pour un vrai déploiement, utiliser identifiants/ACL/TLS.

Test natif (sur le même PC) :

Terminal A :
```powershell
mosquitto_sub -h 127.0.0.1 -t test/topic -v
```
Terminal B :
```powershell
mosquitto_pub -h 127.0.0.1 -t test/topic -m "HELLO MQTT"
```
Le terminal A doit afficher `test/topic HELLO MQTT`.

## 4. Brancher MQTT à Django

**DEMARRER.bat lance déjà cet abonné.** La commande suivante est réservée au mode manuel, sans autre abonné Django :

```powershell
python manage.py mqtt_subscriber
```

Message attendu : `MQTT connecte — abonnement sensors/+/dht11`.

Dans un troisième terminal, envoyez des températures :

```powershell
python simulate_sensor.py --temperature 5 --humidity 40
python simulate_sensor.py --temperature 9 --humidity 45
python simulate_sensor.py --temperature 11 --humidity 50
python simulate_sensor.py --temperature 6 --humidity 55
```

Le subscriber reçoit ces JSON puis stocke les mesures. Ouvrez le dashboard pour voir l'incident et sa clôture. Cette méthode évite les difficultés de guillemets JSON dans PowerShell.

Alternative conforme au professeur dans `cmd.exe` :

```cmd
mosquitto_pub -h 127.0.0.1 -t sensors/test/dht11 -m "{\"temperature\":25.0,\"humidity\":40}"
```

### Tester LED sans carte

Lancez en parallèle :

```powershell
mosquitto_sub -h 127.0.0.1 -t devices/esp8266-001/cmd/led -v
```

Cliquez **Allumer la LED** / **Éteindre la LED** sur le dashboard connecté. Le subscriber ci-dessus doit afficher `ON` et `OFF`. Cela vérifie la **publication MQTT**, mais pas une LED physique.

## 5. Connecter réellement l'ESP8266

Matériel : NodeMCU ESP8266, module DHT11, LED + résistance 220–330 Ω, breadboard, câbles Dupont, câble USB. **Débranchez l'alimentation avant tout câblage.**

- DHT11 : VCC → 3V3 (si compatible avec votre module), GND → GND, DATA → D1 (GPIO5).
- LED externe : D2 (GPIO4) → résistance (~220–330 Ω) → anode LED (patte longue), cathode → GND.
- Vérifier le câblage exact de la carte et du module (les modules DHT11 à 3 et 4 broches diffèrent ; un capteur nu nécessite une résistance pull-up adéquate).

Dans **Arduino IDE** :

1. Installer le support des cartes ESP8266, les bibliothèques **DHT sensor library** (+ Adafruit Unified Sensor si nécessaire) et **PubSubClient**.
2. Ouvrir `arduino/esp8266_dht_led/esp8266_dht_led.ino`.
3. Copier `arduino/esp8266_dht_led/secrets.example.h` vers `arduino/esp8266_dht_led/secrets.h` dans le même dossier.
4. Modifier **dans secrets.h seulement** le SSID, le mot de passe Wi-Fi et `MQTT_SERVER_IP` (IP IPv4 de votre PC qui héberge Mosquitto obtenue avec `ipconfig`). Ne copiez pas l'IP de l'exemple si elle ne correspond pas à votre réseau.
5. Configurer Mosquitto pour écouter sur une interface accessible à l'ESP8266 **sur un réseau de laboratoire autorisé**. Configurer pare-feu et, en dehors d'une démonstration isolée, une authentification MQTT.
6. Sélectionner la carte NodeMCU ESP8266, le port série, téléverser et ouvrir le **moniteur série à 115200 bauds**.

Topics :
- `sensors/esp8266-001/dht11` : `{"temperature":5.5,"humidity":43.0}`
- `devices/esp8266-001/cmd/led` : `ON` / `OFF`
- `devices/esp8266-001/state/led` : état annoncé par la carte (pour diagnostic)

**Important :** le code du capteur publie la première valeur dès que Wi-Fi/MQTT sont connectés, puis toutes les **20 minutes**. `mqttClient.loop()` tourne en continu pour recevoir des commandes LED pendant cet intervalle. Pour une démonstration accélérée, modifiez temporairement `MEASUREMENT_INTERVAL_MS` à `10000UL` puis remettez 20 minutes.

## 6. Gmail et Telegram

Les deux canaux sont configurés au premier lancement. Le programme utilise directement .env sans le modifier. Aucun import ni aucune ressaisie. Ne publiez pas cette archive privée.

- La page [Notifications](http://127.0.0.1:8000/alertes/) est réservée à l’administration locale. **Activé** indique un canal configuré et autorisé ; la livraison dépend aussi du réseau et du fournisseur.
- **Tester Gmail** et **Tester Telegram** envoient chacun un vrai message sans créer d'incident, même si le canal est en pause. Aucun test n'est envoyé au démarrage.
- Les températures hors des seuils configurés ouvrent un incident. Les canaux actifs sont sollicités une fois à l’ouverture. Les anomalies consécutives du même incident ne renvoient pas de notifications. Le retour à la normale clôture l’incident. Une nouvelle anomalie ouvre un nouvel incident.
- Les modifications éventuelles via **Modifier les réglages** sont enregistrées séparément dans .env.alertes. Laissez vides les champs à conserver. L’application et l’abonné MQTT relisent les modifications au prochain envoi. Le fichier fourni reste intact.
- Ne diffusez pas les fichiers de configuration, la console ou la base d’une installation utilisée.

## 7. Paramètres administrateur

Connectez-vous à `/admin/` avec le superuser, ouvrez **Paramètres du réfrigérateur** et modifiez la seule ligne de configuration : seuil bas, seuil haut, nom, intervalle. L'intervalle est informatif pour le dashboard ; pour modifier la fréquence Arduino, changez aussi la constante `MEASUREMENT_INTERVAL_MS` et téléversez à nouveau. Les seuils utilisés pour la détection viennent de SQLite.

## 8. Confidentialité du projet

Version pour usage local uniquement. Ne publiez pas ce ZIP, même pour un rendu de cours. Il contient des identifiants privés dans .env, en clair. Une copie destinée à un dépôt ou une soutenance doit être préparée sans les fichiers privés, la base utilisée, les sauvegardes, les journaux, la configuration de la carte et les dossiers virtuels.

## 9. Tests et livrables

```powershell
python manage.py check
python manage.py test DHT
python manage.py makemigrations --check --dry-run
```

**Tests manuels conseillés :**

| Séquence | Effet attendu |
| --- | --- |
| 2, 5, 8 °C | Pas d'incident |
| 9 °C | Ouverture incident #N |
| 10, 11, 12 °C | Même incident ; min/max actualisés ; rôle MANAGER visible à la 4e mesure anormale |
| 13, 14, 15 °C | CEO visible à la 7e mesure anormale |
| 6 °C | Clôture automatique ; incident archivé |
| ACK par TECH | ACK1 + message, sans fermer incident |
| ACK par MANAGER et CEO | ACK2 / ACK3 indépendants |
| Un second ACK du même rôle | Refus HTTP 403 |
| POST LED ON/OFF | Publication de commande MQTT |

Captures recommandées : connexion, cartes/température, courbes, incident ouvert, trois ACK, archives, terminal MQTT, programme Arduino, éventuelles alertes Gmail/Telegram avec données masquées.

## 10. MQTT / HTTP / CoAP : différences à expliquer

| Protocole | Mode | Atout principal | Limite |
| --- | --- | --- | --- |
| HTTP | Client / serveur (requête-réponse) | APIs REST simples, universelles | Polling ou WebSocket nécessaires pour une forte réactivité |
| MQTT | Publication / abonnement via broker | Léger, bidirectionnel, QoS | Nécessite broker et contrôle des accès |
| CoAP | Client / serveur, orienté objets contraints (UDP) | Faible surcharge, IoT peu puissant | Interopérabilité / infrastructure spécifique |

## 11. Limites explicites de la version de TP

- Une seule enceinte froide et trois rôles. L'escalade est déclenchée **par nombre de mesures anormales**, non par délai ou nombre d'emails.
- Les durées d'incident sont calculées avec les horodatages réels de réception ; en simulation rapprochée elles peuvent valoir 0 minute.
- La commande LED est publiée mais n'attend pas de confirmation physique ; le topic d'état matériel peut être écouté séparément.
- Le broker TCP du TP ne comporte pas automatiquement chiffrement TLS ; utilisation strictement locale recommandée.
- Sans authentification `SENSOR_API_KEY`, l'API HTTP POST est ouverte : uniquement pour un réseau de TP de confiance ; ne jamais publier sur Internet telle quelle.
- Le lanceur démarre Django et un processus MQTT. Le broker Mosquitto et la carte restent des éléments externes. Le portail Web est local, réservé à cette démo.
- Le dashboard a un rafraîchissement **toutes les 15 secondes**, mais cela ne crée pas de mesure : seul l'ESP8266 ou la simulation écrit en base.

## Références techniques

- Django migrations : https://docs.djangoproject.com/en/6.0/topics/migrations/
- Paho MQTT Python (callbacks 2.x) : https://eclipse.dev/paho/files/paho.mqtt.python/html/
- Mosquitto : https://mosquitto.org/documentation/
