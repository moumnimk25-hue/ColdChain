"""Les deux transports d'origine, avec état par canal, sans secrets dans les journaux."""
import logging
from django.conf import settings
from django.core.mail import send_mail
from .models import ParametresFroid
from .reglages import lire

logger = logging.getLogger(__name__)


def envoyer_gmail(conf, sujet, message):
    try:
        resultat = send_mail(sujet, message, conf.expediteur,
                             [a.strip() for a in conf.destinataires.split(',') if a.strip()],
                             auth_user=conf.expediteur, auth_password=conf.mot_gmail,
                             fail_silently=False)
        return resultat == 1
    except Exception:
        logger.warning("Envoi Gmail impossible. Vérifier les paramètres et la connexion.")
        return False


def envoyer_telegram(conf, message):
    try:
        import telebot
        bot = telebot.TeleBot(conf.jeton, threaded=False)
        bot.send_message(conf.discussion, message, timeout=10)
        return True
    except Exception:
        logger.warning("Envoi Telegram impossible. Vérifier les paramètres et la connexion.")
        return False


def notifier_nouvel_incident(incident):
    if getattr(settings, 'NOTIFICATIONS_SILENCIEUSES', False):
        return
    conf = lire()
    if not (conf.gmail or conf.telegram):
        return
    parametres = ParametresFroid.obtenir()
    message = (f'ColdChain • Incident n°{incident.pk} — {parametres.nom_refrigerateur}\n'
               f'Température : {incident.temperature_max:.1f} °C. '
               f'Plage prévue : {parametres.temperature_min:g} à {parametres.temperature_max:g} °C.')
    if conf.gmail and conf.gmail_pret:
        envoyer_gmail(conf, 'Alerte Cold Chain', message)
    if conf.telegram and conf.telegram_pret:
        envoyer_telegram(conf, message)


def tester_canal(canal):
    conf = lire()
    texte = "ColdChain • Message de test. Aucun incident n’a été créé."
    if canal == 'gmail' and conf.gmail_pret:
        return envoyer_gmail(conf, 'Test ColdChain', texte)
    if canal == 'telegram' and conf.telegram_pret:
        return envoyer_telegram(conf, texte)
    return False
