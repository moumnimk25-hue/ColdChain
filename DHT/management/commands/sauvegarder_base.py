"""Crée une copie indépendante de la base SQLite, sans écraser le dossier de travail."""
from contextlib import closing
import sqlite3
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone


class Command(BaseCommand):
    help = "Sauvegarde locale de SQLite dans sauvegardes/."

    def handle(self, *args, **options):
        racine = settings.BASE_DIR
        base = racine / 'db.sqlite3'
        if not base.is_file():
            raise CommandError('Base absente. Lancez initialiser.py.')
        dossier = racine / 'sauvegardes'
        dossier.mkdir(exist_ok=True)
        dest = dossier / timezone.localtime().strftime('coldchain-%Y%m%d-%H%M%S-%f.sqlite3')
        with closing(sqlite3.connect(base.as_uri()+'?mode=ro', uri=True)) as src:
            with closing(sqlite3.connect(dest)) as cible:
                src.backup(cible)
                if cible.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                    raise CommandError('Verification SQLite en echec.')
        self.stdout.write(self.style.SUCCESS(f'Sauvegarde locale verifiee : {dest}'))
