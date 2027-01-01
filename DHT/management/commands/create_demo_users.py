"""Provision des profils sans changer les attributions d'une base existante."""
from secrets import token_urlsafe
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from DHT.models import Operateur


class Command(BaseCommand):
    help = 'Crée les comptes de TP manquants et conserve les profils existants.'

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        for username, role in [('tech', 'TECH'), ('manager', 'MANAGER'), ('ceo', 'CEO')]:
            profil = Operateur.objects.select_related('user').filter(role=role).first()
            if profil:
                self.stdout.write(f'{role} : {profil.user.username} (compte conserve)')
                continue
            if User.objects.filter(username=username).exists():
                self.stdout.write(self.style.WARNING(
                    f'{username} existe. Associez le profil {role} dans /admin/ apres verification.'))
                continue
            password = token_urlsafe(12)
            user = User.objects.create_user(username=username, password=password)
            Operateur.objects.create(user=user, role=role)
            self.stdout.write(f'{username}  ->  {password}')
        self.stdout.write(self.style.SUCCESS('Conservez les mots de passe dans un endroit prive.'))
