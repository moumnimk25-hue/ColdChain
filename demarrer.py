"""Démarrage local sur Windows. Le serveur reste lié uniquement à 127.0.0.1."""
from pathlib import Path
import os
from secrets import token_urlsafe
import subprocess
import sys
import threading
import webbrowser

ROOT = Path(__file__).resolve().parent
HOTE = '127.0.0.1'


def creer_compte_local():
    """Provision locale : ne change JAMAIS un compte existant."""
    from django.contrib.auth import get_user_model
    from django.db import transaction
    User = get_user_model()
    with transaction.atomic():
        if User.objects.filter(is_superuser=True).exists() or User.objects.filter(username='admin').exists():
            return None
        mdp = token_urlsafe(15)
        compte = User.objects.create_superuser(username='admin', password=mdp)
    print('\n PREMIER LANCEMENT | Garde ce mot de passe en prive (affiche une fois).')
    print(' Compte principal : admin')
    print(' Mot de passe     :', mdp)
    print(' Ne partage ni cette fenetre, ni les fichiers .env et .env.alertes.\n', flush=True)
    return compte


def demarrer(navigateur=None, port=8000, mqtt=True):
    os.chdir(ROOT)
    # Vérifier la configuration locale sans réécrire le fichier fourni.
    subprocess.run([sys.executable, 'configure_local.py'], check=True)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'projet.settings')
    os.environ['DJANGO_DEBUG'] = '0'
    import django
    django.setup()
    from django.core.management import call_command
    from django.core.servers.basehttp import ThreadedWSGIServer, WSGIRequestHandler
    from django.core.wsgi import get_wsgi_application
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from DHT.alertes import inviter
    from DHT.reglages import lire
    from django.conf import settings

    try:
        serveur = ThreadedWSGIServer((HOTE, port), WSGIRequestHandler)
    except OSError:
        print("Le port local est occupe. Si ColdChain est deja ouvert, utilise sa fenetre.")
        return 1
    with serveur:
        serveur.set_app(StaticFilesHandler(get_wsgi_application()))
        call_command('migrate', interactive=False, verbosity=0)
        call_command('check')
        call_command('create_demo_users')
        compte = creer_compte_local()
        lien = f'http://{HOTE}:{serveur.server_port}/'
        destination = lien + 'bienvenue/#' + inviter(compte) if compte else lien + 'alertes/'
        conf = lire()
        print(' Gmail    :', 'active' if conf.gmail else 'en pause' if conf.gmail_pret else 'a completer')
        print(' Telegram :', 'active' if conf.telegram else 'en pause' if conf.telegram_pret else 'a completer')
        print(' Application :', lien)
        print(' Garde cette fenetre ouverte. Ctrl+C pour arreter Django et son ecoute MQTT.',flush=True)
        ecoute = None
        try:
            if mqtt:
                ecoute = subprocess.Popen([sys.executable, '-u', 'manage.py', 'mqtt_subscriber'], cwd=ROOT)
            ouvrir = navigateur or webbrowser.open
            threading.Thread(target=ouvrir, args=(destination,), daemon=True).start()
            serveur.serve_forever()
        except KeyboardInterrupt:
            print('Arret de ColdChain.')
        finally:
            if ecoute is not None and ecoute.poll() is None:
                ecoute.terminate()
                try:
                    ecoute.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    ecoute.kill()
                    ecoute.wait()
    return 0


if __name__ == '__main__':
    try:
        sys.exit(demarrer())
    except subprocess.CalledProcessError as erreur:
        sys.exit(erreur.returncode)
    except KeyboardInterrupt:
        pass
