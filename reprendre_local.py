"""Copie locale des paramètres privés, avec reprise facultative d'une base du même projet."""
from argparse import ArgumentParser
from contextlib import closing
from pathlib import Path
import os
import sqlite3
from tempfile import TemporaryDirectory

RACINE = Path(__file__).resolve().parent


def verifier_base(connexion, vierge=False):
    tables = {nom.lower() for nom, in connexion.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'")}
    attendues = {'dht_incident', 'dht_operateur', 'dht_dht11', 'dht_commandeled',
                 'dht_parametresfroid', 'auth_user', 'django_migrations'}
    if not attendues <= tables:
        raise ValueError('Base incompatible. Choisissez un dossier ColdChain avec les memes modeles.')
    if connexion.execute("PRAGMA quick_check").fetchone()[0] != 'ok':
        raise ValueError('Base SQLite endommagee.')
    if vierge:
        for table in tables:
            if table.startswith("dht_") or table in ('auth_user', 'auth_group', 'django_session', 'django_admin_log'):
                nom = table.replace('"', '""')
                if connexion.execute(f'SELECT 1 FROM "{nom}" LIMIT 1').fetchone():
                    raise ValueError("La base de destination est deja utilisee. Extrayez le ZIP dans un nouveau dossier.")


def reprendre(source, avec_base=False, racine=RACINE):
    source = Path(source).expanduser().resolve()
    if source == racine.resolve() or not (source / 'manage.py').is_file():
        raise ValueError("Selectionnez l'ancien dossier contenant manage.py, different du nouveau dossier.")
    env_source = source / '.env'
    env_cible = racine / '.env'
    if env_cible.exists():
        raise ValueError("Le .env local existe deja. Aucun ecrasement. Utilisez un dossier neuf.")
    if not env_source.is_file():
        raise ValueError('Aucun .env trouve. Consultez LIRE_EN_PREMIER.txt pour la copie manuelle.')
    if not any(ligne.strip().startswith('DJANGO_SECRET_KEY=') and ligne.split('=',1)[1].strip()
               for ligne in env_source.read_text(encoding='utf-8-sig').splitlines()):
        raise ValueError('Ancien .env incompatible. Reportez uniquement les valeurs utiles a la main.')
    base = racine / 'db.sqlite3'
    with TemporaryDirectory(dir=racine) as rep:
        copie = Path(rep) / 'db.sqlite3'
        if avec_base:
            origine = source / 'db.sqlite3'
            if not origine.is_file() or base.is_symlink():
                raise ValueError('Fichier db.sqlite3 absent ou destination invalide.')
            if base.exists():
                with closing(sqlite3.connect(base.as_uri()+'?mode=ro', uri=True)) as neuve:
                    verifier_base(neuve, vierge=True)
                    structure = {t: list(neuve.execute(f'PRAGMA table_info("{t}")'))
                                 for t, in neuve.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'DHT_%'")}
            else:
                raise ValueError('Utilisez un nouveau dossier extrait avec la base fournie.')
            with closing(sqlite3.connect(origine.as_uri()+'?mode=ro', uri=True)) as ancien:
                verifier_base(ancien)
                for table, colonnes in structure.items():
                    if list(ancien.execute(f'PRAGMA table_info("{table}")')) != colonnes:
                        raise ValueError('Schema incompatible. La base d origine est inchangee.')
                with closing(sqlite3.connect(copie)) as sortie:
                    ancien.backup(sortie)
                    verifier_base(sortie)
        with env_cible.open('xb') as f:
            f.write(env_source.read_bytes())
        if avec_base:
            os.replace(copie, base)
    print('Copie du .env effectuee sans afficher les valeurs.')
    if avec_base:
        print('Base reprise avec les comptes et les mesures. Ancien dossier inchange.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('dossier', nargs='?', help='Ancien dossier contenant manage.py')
    parser.add_argument('--base', action='store_true', help='Reprendre aussi une base ColdChain compatible')
    args = parser.parse_args()
    dossier = args.dossier or input('Ancien dossier ColdChain (contenant manage.py) : ').strip().strip('"')
    if not dossier:
        parser.error('Dossier requis.')
    try:
        reprendre(dossier, args.base)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
