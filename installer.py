"""Amorçage sans activation PowerShell. Pas de réseau si les dépendances sont déjà installées."""
import hashlib
from pathlib import Path
import subprocess
import sys
import venv

RACINE = Path(__file__).resolve().parent
ENV = RACINE/'.venv'
PYTHON = ENV/('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
REQUIS = RACINE/'requirements.txt'
MARQUE = ENV/'.coldchain-ok'


def main():
    if sys.version_info < (3,10):
        sys.exit('Utilisez Python 3.12 ou 3.13 avec pip et venv.')
    if not PYTHON.is_file():
        print("[1/3] Creation de l'environnement Python...", flush=True)
        venv.EnvBuilder(with_pip=True).create(ENV)
    def lancer(*args, **kw):
        return subprocess.run([str(PYTHON), *args], cwd=RACINE, **kw)
    empreinte = hashlib.sha256(REQUIS.read_bytes()).hexdigest()
    installe = MARQUE.is_file() and MARQUE.read_text().strip() == empreinte
    if not installe or lancer('-c', 'import django, rest_framework, paho.mqtt.client, telebot, dotenv',
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        print('[2/3] Installation des bibliotheques (Internet requis au premier lancement)...',flush=True)
        lancer('-m','pip','install','--disable-pip-version-check','-r',str(REQUIS),check=True)
        MARQUE.write_text(empreinte)
    print('[3/3] Preparation de la base et de ColdChain...',flush=True)
    fichier = 'initialiser.py' if '--installation' in sys.argv else 'demarrer.py'
    return lancer('-u', fichier).returncode


if __name__ == '__main__':
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
    except KeyboardInterrupt:
        pass
