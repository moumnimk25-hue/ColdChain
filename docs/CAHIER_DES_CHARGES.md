# Cahier des charges — Cold Chain Monitoring (version intégrée)

## Contexte
Superviser une enceinte frigorifique pédagogique à l'aide d'un DHT11/ESP8266 et d'une application Django, avec journalisation, gestion des incidents et intervention humaine. Les consignes manuscrites et les TP servent de base ; les choix de démonstration non explicitement imposés sont signalés ci-dessous.

## Exigences fonctionnelles

| Identifiant | Exigence | Emplacement |
|---|---|---|
| F01 | Mesurer température et humidité | `Dht11`, `mqtt_subscriber`, Arduino |
| F02 | Envoyer des mesures toutes les 20 minutes | constante `MEASUREMENT_INTERVAL_MS` de l'ESP8266 |
| F03 | Visualiser 24 heures de mesures, état actuel et courbe | `dashboard.html`, `dashboard.js`, `/api/status/` |
| F04 | Détecter hors plage inclusive 2 à 8 °C | `services.traiter_mesure` |
| F05 | Ouvrir un incident et en conserver les min/max | `Incident` |
| F06 | Clôturer l'incident au retour normal | `Incident.cloturer` |
| F07 | Un utilisateur par rôle TECH / MANAGER / CEO | `Operateur.role` unique |
| F08 | Escalade selon nombres de mesures anormales 1, 4, 7 | `services.role_visible` |
| F09 | Acquitter indépendamment et laisser un commentaire immuable | `views.acquitter`, `Incident.ack1..ack3` |
| F10 | Archiver, filtrer, exporter CSV | `views.archive`, `views.exporter_*_csv` |
| F11 | Administrateur change seuils et paramètre du réfrigérateur | `ParametresFroid` dans `/admin/` |
| F12 | API GET sécurisée, POST utilisable en TP | `api.py` et option `SENSOR_API_KEY` |
| F13 | Bidirectionnel LED ON/OFF via MQTT | `mqtt.py`, `views.commander_led`, Arduino |
| F14 | Possibilité d'alertes Gmail/Telegram | `notifications.py` (optionnel) |
| F15 | Tester sans capteur physique | `demo_measurements` et `simulate_sensor.py` |

## Exigences non fonctionnelles

- Code accessible en français et architecture Django MVC/MTV simple.
- Base SQLite locale ; transactions pour l'enregistrement des mesures.
- Les informations sensibles proviennent d'un fichier `.env` local non publié.
- Fonctionnement local sur Windows (VS Code ou PyCharm).
- Dashboard JavaScript sans dépendances externes de CDN.
- Pas de publication des secrets ; pare-feu réseau pour tout accès MQTT sur Wi-Fi.

## Différences entre les séquences de TP

- Ancien TP : Gmail/Telegram à `temp > 25 °C` ; nouveau projet Cold Chain : incident hors `2..8 °C`.
- TP en 4 étapes : progression pédagogique. Cette archive rassemble directement le résultat final proposé.
- TP MQTT : la couche de transport est ajoutée sans supprimer l'ancienne API HTTP.
- Limites : ce projet reconstruit n'est pas une copie du ZIP Classroom ; les détails de ses fichiers d'étapes exacts ne sont pas vérifiables ici.

## Scénarios de recette

1. 5 °C : aucun incident.
2. 9 → 10 → 12 °C : un incident ouvert, extrêmes enregistrés.
3. À partir de la 4e anomalie : MANAGER autorisé à acquitter.
4. À partir de la 7e anomalie : CEO autorisé.
5. TECH acquitte : ACK1 vrai, incident reste ouvert.
6. 6 °C : le même incident est clôturé avec début, fin et durée.
7. La page archives montre l'incident et permet l'export CSV.
8. MQTT : `sensors/test/dht11` enregistré ; commande `ON` publiée sur `devices/esp8266-001/cmd/led`.
