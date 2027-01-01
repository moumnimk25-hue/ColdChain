# Base SQLite livrée

Le fichier db.sqlite3 se trouve à côté de manage.py. Le schéma est déjà créé.
Les modèles se trouvent dans DHT/models.py et la migration dans DHT/migrations/0001_initial.py.
Le fichier schema.sql est une copie de référence de la base initiale. Aucune importation SQL manuelle n’est nécessaire.

| Table | Champs et fonction |
|---|---|
| DHT_dht11 | Température, humidité, horodatage et source |
| DHT_incident | Début, fin, durée, état, min/max, compteur, trois accusés datés et trois messages |
| DHT_operateur | Un profil par utilisateur et un seul utilisateur par rôle |
| DHT_parametresfroid | Nom du réfrigérateur, seuils et intervalle de référence |
| DHT_commandeled | Commande ON/OFF, date, auteur et succès de publication |
| auth_user | Comptes Django et mots de passe hachés après initialisation |
| django_migrations | Historique des migrations appliquées |

Le compteur compte les mesures hors plage pour un même incident. Le retour à une température conforme le clôture sans ajouter d’anomalie. La durée est arrondie à la minute inférieure. L’incident suivant recommence à 1.
La configuration est créée à la première utilisation du tableau de bord ou à la réception de la première mesure. Les seuils peuvent ensuite être ajustés dans l’administration. L’intervalle réel du capteur reste défini dans le programme de la carte.

### Réutiliser ou recréer la base

Lancer python initialiser.py depuis un environnement Python avec les dépendances installées. Les migrations déjà appliquées sont conservées. Une base manquante est recréée avec ses tables. Cette commande ne restaure pas des données perdues. Pour reprendre l’historique d’une installation ColdChain compatible, consulter la section de sauvegarde et de restauration ci-dessous.

### Sauvegarde et restauration locales

Depuis le dossier contenant manage.py, utiliser python manage.py sauvegarder_base dans l’environnement virtuel. La commande crée et vérifie un fichier daté dans sauvegardes/.
Pour restaurer, arrêter Django et le récepteur MQTT, conserver les fichiers de base actuels dans un autre dossier, copier la sauvegarde choisie sous le nom db.sqlite3 à côté de manage.py, puis lancer python manage.py migrate et python manage.py check. Garder le .env du même projet. Les sauvegardes contiennent l’historique et les comptes. Gardez-les privées.
