from django.core.management.base import BaseCommand
from django.test.utils import override_settings
from contextlib import nullcontext
from DHT.services import enregistrer_mesure


class Command(BaseCommand):
    help = 'Cree une demonstration de mesures sans Arduino ni Mosquitto : 5, 9, 10, 12, 1, 6 °C.'

    def add_arguments(self, parser):
        parser.add_argument('--silencieux', action='store_true',
                            help="Ne pas envoyer d’alerte pour cette simulation uniquement.")
        parser.add_argument('--temperatures', nargs='+', type=float, default=[5, 9, 10, 12, 1, 6])

    def handle(self, *args, **options):
        contexte = override_settings(ALERT_NOTIFICATIONS_ENABLED=False, NOTIFICATIONS_SILENCIEUSES=True) if options['silencieux'] else nullcontext()
        with contexte:
            self.simuler(options['temperatures'])

    def simuler(self, temperatures):
        for temperature in temperatures:
            mesure = enregistrer_mesure(temperature, 55, source='simulation')
            self.stdout.write(f'OK #{mesure.pk}: {temperature} °C')
        self.stdout.write(self.style.SUCCESS('Demonstration terminee. Ouvrez / dans le navigateur.'))
