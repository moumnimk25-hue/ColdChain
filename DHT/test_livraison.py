"""Recette du TP, sur une base de test isolée, sans envoi extérieur."""
import csv
from io import StringIO
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from django.core.management import call_command
from .models import Dht11, Incident, Operateur
from .services import enregistrer_mesure


@override_settings(ALERTES_LOCALES=None, ALERT_NOTIFICATIONS_ENABLED=False, SENSOR_API_KEY='')
class RecetteColdChain(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.comptes = {}
        for role in ('TECH', 'MANAGER', 'CEO'):
            user = get_user_model().objects.create_user(username=role.lower())
            Operateur.objects.create(user=user, role=role)
            cls.comptes[role] = user

    def setUp(self):
        self.client.force_login(self.comptes['TECH'])

    def mesure(self, t):
        return enregistrer_mesure(t, 53, source='test')

    def test_affichage_dashboard_et_actualisation(self):
        self.assertNotContains(self.client.get('/'), 'data-role=')
        for i in range(1, 8):
            self.mesure(9)
            fragment = self.client.get('/api/status/').json()['suivi_html']
            page = self.client.get('/')
            for code, niveau in [('TECH', 1), ('MANAGER', 4), ('CEO', 7)]:
                marque = f'data-role="{code}"'
                self.assertEqual(marque in fragment, i >= niveau)
                self.assertEqual(marque in page.content.decode(), i >= niveau)
        self.mesure(8)
        self.assertEqual(self.client.get('/api/status/').json()['suivi_html'], '')
        self.assertNotContains(self.client.get('/'), 'data-role=')

    def test_trois_accuses_et_messages_conserves(self):
        for niveau, role in [(1, 'TECH'), (4, 'MANAGER'), (7, 'CEO')]:
            while Dht11.objects.count() < niveau:
                self.mesure(10)
            self.client.force_login(self.comptes[role])
            i = Incident.objects.get()
            url = f'/incidents/{i.pk}/ack/'
            self.assertEqual(self.client.post(url, {'message': f'Message {role}'}).status_code, 302)
            self.assertEqual(self.client.post(url, {'message':'Modification'}).status_code, 403)
            self.assertIn('Reçu à', self.client.get('/api/status/').json()['suivi_html'])
            self.assertNotContains(self.client.get(f'/incidents/{i.pk}/'), 'class="ack-form"')
        self.mesure(5)
        i.refresh_from_db()
        self.assertEqual([i.message1, i.message2, i.message3],
                         ['Message TECH', 'Message MANAGER', 'Message CEO'])
        self.assertFalse(i.en_cours)
        self.assertTrue(i.ack1 and i.ack2 and i.ack3)

    def test_sequence_prof_et_archives(self):
        for temp in [5, 9, 11, 1, 6, 2, 8, 9]:
            reponse = self.client.post('/api/post', {'temp':temp, 'hum':52}, content_type='application/json')
            self.assertEqual(reponse.status_code, 201)
        resultat = self.client.post('/api/post', {'temp':None, 'hum':60}, content_type='application/json')
        self.assertEqual(resultat.status_code, 400)
        self.assertEqual(Dht11.objects.count(), 8)
        self.assertEqual(Incident.objects.count(), 2)
        i = Incident.objects.get(en_cours=False)
        self.assertEqual((i.compteur_anomalies, i.temperature_min, i.temperature_max), (3, 1, 11))
        self.assertEqual(i.duree, i.fin - i.debut)
        self.assertEqual(Incident.objects.get(en_cours=True).compteur_anomalies, 1)
        page = self.client.get('/incident/archive/')
        self.assertContains(page, 'Mesures anormales')
        self.assertContains(page, 'class="anomaly-count">3</strong>')

    def test_archives_csv_filtre(self):
        for t in [9, 10, 5, 12]:
            self.mesure(t)
        i = Incident.objects.get(en_cours=False)
        i.message1 = '=TEST'
        i.save(update_fields=['message1'])
        date = timezone.localdate(i.debut).isoformat()
        reponse = self.client.get('/export/incidents.csv', {'archives':1, 'debut':date, 'fin':date})
        lignes = list(csv.DictReader(StringIO(reponse.content.decode('utf-8-sig'))))
        self.assertEqual(len(lignes), 1)
        self.assertEqual(lignes[0]['compteur_anomalies'], '2')
        self.assertEqual(lignes[0]['message1'], "'=TEST")
        self.assertEqual(self.client.get('/export/incidents.csv', {'archives':1, 'debut':'invalide'}).status_code, 400)
        self.assertEqual(self.client.get('/incident/archive/', {'debut':'2100-01-01'}).context['incidents'].paginator.count, 0)
        self.assertContains(self.client.get('/incident/archive/', {'debut':'2026-03-03','fin':'2026-02-01'}), 'précéder')

    def test_pagination_des_archives(self):
        t = timezone.now()
        Incident.objects.bulk_create([Incident(debut=t, fin=t, en_cours=False, temperature_min=10,
                                              temperature_max=11) for _ in range(26)])
        self.assertContains(self.client.get('/incident/archive/'), 'Suivante')
        self.assertEqual(len(self.client.get('/incident/archive/?page=2').context['incidents']), 1)

    def test_api_et_acces_sans_profil(self):
        self.mesure(9)
        self.client.force_login(get_user_model().objects.create_user('visiteur'))
        self.assertEqual(self.client.get('/incidents/').status_code, 403)
        self.assertEqual(self.client.get('/api/status/').json()['suivi_html'], '')
        self.client.logout()
        self.assertEqual(self.client.get('/api/').status_code, 403)
        self.assertEqual(self.client.get('/api/status/').status_code, 302)

    @override_settings(ALERTES_LOCALES=None, ALERT_NOTIFICATIONS_ENABLED=True, EMAIL_HOST_USER='test@example.invalid',
                       EMAIL_HOST_PASSWORD='exemple', ALERT_EMAIL_TO='dest@example.invalid',
                       TELEGRAM_TOKEN='exemple', TELEGRAM_CHAT_ID='100')
    @patch('telebot.TeleBot')
    @patch('DHT.notifications.send_mail')
    def test_notifications_simulees_une_fois_par_ouverture(self, email, telegram):
        with self.captureOnCommitCallbacks(execute=True):
            for t in [5, 9, 11, 6, 1]:
                self.mesure(t)
        self.assertEqual(email.call_count, 2)
        self.assertEqual(telegram.return_value.send_message.call_count, 2)

    @patch('DHT.views.publier_commande_led')
    def test_commande_led_simulee(self, publier):
        for etat in ['ON', 'OFF']:
            r = self.client.post('/api/led/', {'state':etat}, content_type='application/json')
            self.assertEqual(r.status_code, 200)
            publier.assert_called_with(etat)
        self.assertEqual(publier.call_count, 2)

    def test_provision_repetee_sans_reaffecter_les_comptes(self):
        user = self.comptes['MANAGER']
        user.username = 'responsable'
        user.save()
        call_command('create_demo_users', stdout=StringIO())
        self.assertEqual(Operateur.objects.get(role='MANAGER').user_id, user.pk)
        self.assertFalse(get_user_model().objects.filter(username='manager').exists())



class SimulationIsolee(TransactionTestCase):
    @override_settings(ALERTES_LOCALES=None, ALERT_NOTIFICATIONS_ENABLED=True, EMAIL_HOST_USER='test@example.invalid',
                       EMAIL_HOST_PASSWORD='exemple', ALERT_EMAIL_TO='dest@example.invalid',
                       TELEGRAM_TOKEN='exemple', TELEGRAM_CHAT_ID='100')
    @patch('telebot.TeleBot')
    @patch('DHT.notifications.send_mail')
    def test_simulation_silencieuse(self, email, telegram):
        # Les transactions sont validées pendant la commande, comme sur le PC.
        call_command('demo_measurements', silencieux=True, stdout=StringIO())
        self.assertFalse(email.called)
        self.assertFalse(telegram.called)
        self.assertEqual(Incident.objects.filter(en_cours=False).count(), 1)
