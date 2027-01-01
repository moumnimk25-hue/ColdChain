"""Préparer la clé privée locale, sans modifier les réglages fournis."""
from pathlib import Path
import os
from secrets import token_urlsafe
from tempfile import NamedTemporaryFile
from dotenv import dotenv_values

racine = Path(__file__).resolve().parent
fichier = racine / '.env'


def configurer():
    cle = token_urlsafe(48)
    if fichier.exists():
        texte = fichier.read_text(encoding='utf-8-sig')
        if (dotenv_values(fichier, encoding='utf-8-sig', interpolate=False).get('DJANGO_SECRET_KEY') or '').strip():
            print('Le fichier .env existe deja : aucune modification.')
            return
        # Cas d’un .env limité aux notifications ou d’un modèle copié mais non initialisé.
        contenu = texte.rstrip() + '\nDJANGO_SECRET_KEY=' + cle + '\n'
    else:
        texte = (racine / '.env.example').read_text(encoding='utf-8')
        contenu = texte.replace('DJANGO_SECRET_KEY=\n', 'DJANGO_SECRET_KEY=' + cle + '\n', 1)
    temporaire = None
    try:
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=racine, prefix='.env.', delete=False) as f:
            temporaire = Path(f.name)
            f.write(contenu)
        os.replace(temporaire, fichier)
    finally:
        if temporaire:
            temporaire.unlink(missing_ok=True)
    print('Cle Django locale prete. Ne partage jamais les fichiers .env et .env.alertes.')


if __name__ == '__main__':
    configurer()
