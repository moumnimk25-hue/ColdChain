# Vérifications de cette version privée

- Base SQLite d’origine : intégrité contrôlée, sans comptes ni mesures personnels. Tests et démarrages réalisés sur des bases distinctes.
- Le fichier de configuration fourni reste identique, octet pour octet. Les deux canaux sont actifs, sans fichier intermédiaire. Les valeurs utilisées à l’envoi ont été comparées à celles de l’ancien chargement, sans les afficher.
- 31 tests Django : incidents, profils et escalade, archives, API, contrôle des accès, configuration locale, absence de noms dans le bandeau et absence de formulaire d’import. Vérifications sous Django 5.2 et 6.1.
- Navigateur Chromium : ouverture automatique de la première session, affichage sur ordinateur et mobile, chargement de la configuration, boutons de test et mise en pause puis réactivation de Gmail sans modifier Telegram. Navigation vers le tableau de bord, les incidents, les archives, l’administration et la déconnexion.
- Mesures de test et deux incidents : un seul déclenchement par canal et par nouvel incident. Les transports Gmail et Telegram ont été simulés. Aucune communication avec les comptes réels.
- MQTT : essai avec broker local et carte simulée, écriture d’une mesure dans SQLite et réception des commandes LED ON et OFF.

Les essais ont été effectués sous Linux. Le double-clic Windows, les envois réels par Internet et le capteur physique sur le réseau de destination n’ont pas été vérifiés.
