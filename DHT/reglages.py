"""Réglages des alertes communs au serveur local et à l’abonné MQTT."""
from dataclasses import dataclass, replace
from io import StringIO
import logging
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from threading import RLock

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from dotenv import dotenv_values

VERROU = RLock()
LOG = logging.getLogger(__name__)


class Invalide(ValueError):
    pass


@dataclass(frozen=True, repr=False)
class Reglages:
    expediteur: str = ''
    mot_gmail: str = ''
    destinataires: str = ''
    jeton: str = ''
    discussion: str = ''
    gmail: bool = False
    telegram: bool = False

    @property
    def gmail_pret(self):
        return bool(self.expediteur and self.mot_gmail and self.destinataires)

    @property
    def telegram_pret(self):
        return bool(self.jeton and self.discussion)


def nettoyer(valeur):
    if not isinstance(valeur, str) or len(valeur) > 1024 or any(c in valeur for c in '\n\r\0'):
        raise Invalide('Valeur incorrecte. Vérifie les champs sans ajouter de retour à la ligne.')
    return valeur.strip()


def normaliser(conf):
    """Valider seulement les canaux renseignés ; ne jamais citer une valeur en erreur."""
    if conf.expediteur or conf.destinataires or conf.mot_gmail or conf.gmail:
        if not conf.gmail_pret:
            raise Invalide("Gmail : complète l’adresse, le mot de passe d’application et le destinataire.")
        emails = [x.strip() for x in conf.destinataires.replace(';', ',').split(',') if x.strip()]
        try:
            validate_email(conf.expediteur)
            if not emails or len(emails) > 10:
                raise ValidationError('Destinataires')
            for adresse in emails:
                validate_email(adresse)
        except ValidationError:
            raise Invalide('Vérifie les adresses e-mail (10 destinataires maximum).') from None
        conf = replace(conf, destinataires=','.join(dict.fromkeys(emails)),
                       mot_gmail=conf.mot_gmail.replace(' ', ''))
        if not conf.mot_gmail or conf.mot_gmail.upper().startswith(('VOTRE_', 'YOUR_', 'EXEMPLE_')):
            raise Invalide('Gmail : utilise un vrai mot de passe d’application, pas le modèle.')
    if conf.jeton or conf.discussion or conf.telegram:
        if not re.fullmatch(r'[0-9]+:[a-zA-Z0-9_-]+', conf.jeton):
            raise Invalide('Telegram : vérifie le jeton du bot, avec son préfixe numérique et les deux-points.')
        if not re.fullmatch(r'-?[0-9]+|@[a-zA-Z][a-zA-Z0-9_]{3,}', conf.discussion):
            raise Invalide('Telegram : vérifie l’identifiant de discussion (Chat ID).')
    return conf


CHAMPS = {
    'expediteur': ('EMAIL_HOST_USER', 'EMAIL_USER', 'GMAIL_USER', 'EMAIL_FROM'),
    'mot_gmail': ('EMAIL_HOST_PASSWORD', 'EMAIL_PASSWORD', 'GMAIL_APP_PASSWORD', 'EMAIL_APP_PASSWORD'),
    'destinataires': ('ALERT_EMAIL_TO', 'EMAIL_TO', 'EMAIL_RECEIVER', 'EMAIL_RECIPIENT'),
    'jeton': ('TELEGRAM_TOKEN', 'TELEGRAM_BOT_TOKEN', 'BOT_TOKEN'),
    'discussion': ('TELEGRAM_CHAT_ID', 'CHAT_ID'),
}


def importer(data, ancien):
    """Accepte uniquement les champs d'alerte, sans substitution ni exécution."""
    if len(data) > 65536:
        raise Invalide('Fichier trop volumineux. Sélectionne uniquement le fichier .env de ColdChain.')
    try:
        info = dotenv_values(stream=StringIO(data.decode('utf-8-sig')), interpolate=False)
    except (ValueError, UnicodeError):
        raise Invalide('Sélectionne un fichier .env ColdChain au format texte UTF-8.') from None
    valeurs = {k: nettoyer(next((info[n] for n in noms if info.get(n)), ''))
               for k, noms in CHAMPS.items()}
    if not any(valeurs.values()):
        raise Invalide("Ce fichier ne contient aucun réglage d’alerte rempli. Choisis le .env utilisé sur l’ancien PC, pas .env.example.")
    champs = {}
    for groupe in [('expediteur', 'mot_gmail', 'destinataires'), ('jeton', 'discussion')]:
        if any(valeurs[k] for k in groupe):
            if not all(valeurs[k] for k in groupe):
                raise Invalide('Le fichier est incomplet. Utilise le formulaire pour renseigner un canal à la fois.')
            champs.update({k: valeurs[k] for k in groupe})
    if 'expediteur' in champs:
        champs['gmail'] = True
    if 'jeton' in champs:
        champs['telegram'] = True
    return normaliser(replace(ancien, **champs))


def lire():
    """Les deux processus, HTTP et MQTT, voient les modifications sans redémarrage."""
    chemin = getattr(settings, 'ALERTES_LOCALES', None)
    if chemin is not None and Path(chemin).is_file():
        try:
            valeurs = dotenv_values(chemin, encoding='utf-8-sig', interpolate=False)
            return Reglages(**{k: nettoyer(valeurs.get(n[0]) or '') for k, n in CHAMPS.items()},
                            gmail=valeurs.get('GMAIL_ACTIF') == '1',
                            telegram=valeurs.get('TELEGRAM_ACTIF') == '1')
        except (OSError, UnicodeError, ValueError):
            LOG.warning("Réglages locaux illisibles. Envoi suspendu.")
            return Reglages()
    # Lecture directe : appliquer en mémoire les mêmes conventions que le formulaire.
    # Le fichier .env d'origine reste strictement intact.
    etat = settings.ALERT_NOTIFICATIONS_ENABLED
    valeurs = {k: (getattr(settings, n[0], '') or '').strip() for k, n in CHAMPS.items()}
    valeurs['mot_gmail'] = valeurs['mot_gmail'].replace(' ', '')
    adresses = (x.strip() for x in valeurs['destinataires'].replace(';', ',').split(','))
    valeurs['destinataires'] = ','.join(dict.fromkeys(x for x in adresses if x))
    conf = Reglages(**valeurs)
    return replace(conf, gmail=bool(etat and conf.gmail_pret),
                   telegram=bool(etat and conf.telegram_pret))


def enregistrer(conf):
    conf = normaliser(conf)
    chemin = Path(settings.ALERTES_LOCALES)
    def citer(texte):
        return "'" + texte.replace('\\', '\\\\').replace("'", "\\'") + "'"
    lignes = ['# Regles privees ColdChain. Ne pas publier. Priorite sur .env pour les alertes.',
              f'GMAIL_ACTIF={int(conf.gmail)}', f'TELEGRAM_ACTIF={int(conf.telegram)}']
    lignes.extend(f'{n[0]}={citer(nettoyer(getattr(conf,k)))}' for k,n in CHAMPS.items())
    provisoire = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=chemin.parent,
                                prefix='.env.alertes.', delete=False) as f:
            provisoire = Path(f.name)
            f.write('\n'.join(lignes) + '\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(provisoire, chemin)
    finally:
        if provisoire:
            provisoire.unlink(missing_ok=True)


def modifier(post, fichier=None):
    with VERROU:
        conf = lire()
        if fichier is not None:
            conf = importer(fichier, conf)
        else:
            canal = post.get('canal')
            if canal == 'gmail':
                user = nettoyer(post.get('expediteur', ''))
                mot = nettoyer(post.get('mot_gmail',''))
                if user and user != conf.expediteur and not mot:
                    raise Invalide('Renseigne aussi le mot de passe d’application de cette nouvelle adresse.')
                conf = replace(conf, expediteur=user or conf.expediteur, mot_gmail=mot or conf.mot_gmail,
                               destinataires=nettoyer(post.get('destinataires','')) or conf.destinataires,
                               gmail=post.get('actif') == '1')
            elif canal == 'telegram':
                conf = replace(conf, jeton=nettoyer(post.get('jeton','')) or conf.jeton,
                               discussion=nettoyer(post.get('discussion','')) or conf.discussion,
                               telegram=post.get('actif') == '1')
            else:
                raise Invalide('Canal non reconnu.')
        enregistrer(conf)
