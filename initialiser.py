"""Initialisation locale réutilisable, une fois les dépendances installées."""
from pathlib import Path
import os
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parent
    os.chdir(root)

    def lancer(*args):
        subprocess.run([sys.executable, *args], check=True, cwd=root)

    lancer('configure_local.py')
    lancer('manage.py', 'migrate', '--noinput')
    lancer('manage.py', 'check')
    lancer('manage.py', 'create_demo_users')
    print("Le tableau de bord est pret. Pour un compte admin : python manage.py createsuperuser")


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as erreur:
        sys.exit(erreur.returncode)
