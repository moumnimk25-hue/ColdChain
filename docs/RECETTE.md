# Vérifier ColdChain avant la présentation

## Tests sans modifier ta base

Depuis le dossier de manage.py, après installation, utilise cette commande dans PowerShell.

    .\.venv\Scripts\python.exe manage.py test

Django crée et supprime une base de test indépendante. Les services de messagerie et de commande de la LED sont simulés dans les tests concernés.

## Démonstration avec les trois comptes

Les commandes suivantes enregistrent les mesures dans la base du dossier courant et peuvent fermer un incident existant. Utilise une deuxième extraction avec une base vierge et les seuils par défaut. Coupe le récepteur MQTT de cette copie pour qu'une mesure réelle n'interrompe pas le scénario. L'option --silencieux désactive les envois pour cette simulation uniquement, sans modifier le fichier .env.

Lance Django. Connecte-toi comme tech. Depuis un deuxième terminal PowerShell, entre les commandes ci-dessous une par une. Après chaque commande, clique sur Actualiser ou attends 15 secondes.

1. À 5 °C, aucun incident. À 9 °C, ouverture du premier incident. TECH apparaît.

       .\.venv\Scripts\python.exe manage.py demo_measurements --silencieux --temperatures 5 9

2. Le compteur passe à 4. MANAGER rejoint TECH.

       .\.venv\Scripts\python.exe manage.py demo_measurements --silencieux --temperatures 10 11 12

3. Le compteur passe à 7. CEO rejoint TECH et MANAGER.

       .\.venv\Scripts\python.exe manage.py demo_measurements --silencieux --temperatures 13 14 15

4. Pour chaque rôle, connecte-toi avec le compte correspondant, ouvre Incidents → Détails, écris un commentaire et accuse réception. Vérifie que les trois commentaires restent visibles. Un acquittement ne clôture pas l'incident.

5. Reviens à 6 °C avec cette commande.

       .\.venv\Scripts\python.exe manage.py demo_measurements --silencieux --temperatures 6

6. Ouvre Archives. Il doit y avoir un incident clôturé avec 7 mesures anormales, un minimum de 9 °C et un maximum de 15 °C. Consulte les détails et vérifie l'export de la sélection en CSV.

## Séquence de validation du TP

Dans une base de démonstration, avec un incident initialement fermé, envoie les températures successives via /api/post. Exemple de corps JSON avec une humidité à 50 %.

    {"temp": 9, "hum": 50}

Si tu as configuré SENSOR_API_KEY, ajoute l'en-tête X-Sensor-Key dans le client HTTP.
Le flux HTTP peut déclencher des notifications. Pour une démonstration sans envois, laisse les alertes désactivées dans cette copie.

| °C | Résultat attendu |
|---|---|
| 5 | Aucun incident ouvert |
| 9 | Incident ouvert, min et max à 9 |
| 11 | Deux anomalies, max à 11 |
| 1 | Trois anomalies, min à 1 |
| 6 | Clôture et historique des trois anomalies |
| 2 puis 8 | Aucun nouvel incident |
| 9 | Ouverture d’un nouvel incident |
| null | HTTP 400, aucun changement sur l’incident |

La durée est calculée entre l’ouverture et la clôture. Pour une simulation très rapide, la durée arrondie en minutes peut être nulle. À 20 minutes d'intervalle, 9 → 11 → 1 → 6 représente une heure.

## À vérifier sur ton PC

- En réception MQTT, la source mqtt et l’heure de la dernière mesure doivent se mettre à jour.
- Tester ON puis OFF et observer la LED réelle. L'interface indique la publication MQTT.
- Gmail et Telegram utilisent les deux transports d’origine et la configuration chargée automatiquement. La première anomalie ouvre l’incident et déclenche les canaux activés. La 4e et la 7e anomalie donnent des droits supplémentaires sans répéter l’envoi. Au retour à la normale, une nouvelle anomalie peut de nouveau déclencher une alerte.
- Pour le rendu, capturer le dashboard, les profils, la séquence de températures, les trois commentaires et les archives. Masquer les secrets et les données personnelles.
