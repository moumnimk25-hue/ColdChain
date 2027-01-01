"""Aucun envoi réel ; les secrets de test sont fictifs et les fichiers temporaires."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings, Client
from django.urls import reverse

from . import alertes, reglages
from .services import enregistrer_mesure
from .models import Incident, Dht11


FICHIER = (b'EMAIL_HOST_USER=tp@example.invalid\nEMAIL_HOST_PASSWORD="mot simule"\n'
           b'ALERT_EMAIL_TO=dest@example.invalid\nTELEGRAM_TOKEN=77:SansValeur\n'
           b'TELEGRAM_CHAT_ID=-22\nDJANGO_SECRET_KEY=ne-pas-importer\nMQTT_HOST=ne-pas-importer\n')


@override_settings(ALERT_NOTIFICATIONS_ENABLED=False,ALLOWED_HOSTS=['127.0.0.1','testserver','localhost'])
class IntegrationLocale(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.admin = User.objects.create_superuser('locale',password=None)
        cls.autre = User.objects.create_user('autre')

    def setUp(self):
        rep = TemporaryDirectory()
        self.addCleanup(rep.cleanup)
        self.conf = Path(rep.name)/'.env.alertes'
        o = override_settings(ALERTES_LOCALES=self.conf)
        o.enable()
        self.addCleanup(o.disable)
        self.client = Client(HTTP_HOST='localhost', REMOTE_ADDR='127.0.0.1')
        self.client.force_login(self.admin)
        self.url = reverse('alertes')

    def importer(self, donnees=FICHIER):
        return self.client.post(self.url, {'action':'importer',
                    'fichier':SimpleUploadedFile('.env', donnees, 'text/plain')}, follow=True)

    @override_settings(ALERT_NOTIFICATIONS_ENABLED=True, EMAIL_HOST_USER='tp@example.invalid',
                       EMAIL_HOST_PASSWORD='mot simule', ALERT_EMAIL_TO='dest@example.invalid',
                       TELEGRAM_TOKEN='77:SansValeur', TELEGRAM_CHAT_ID='-22')
    def test_configuration_directe_sans_fichier_intermediaire(self):
        with patch('DHT.notifications.send_mail') as courriel, patch('telebot.TeleBot') as bot:
            page = self.client.get(self.url)
        self.assertFalse(courriel.called or bot.called)
        self.assertFalse(self.conf.exists())
        self.assertEqual(reglages.lire().mot_gmail, 'motsimule')
        self.assertContains(page, 'Activé', count=2)
        for texte in ('mot simule', 'motsimule', '77:SansValeur', 'tp@example.invalid',
                      'type="file"', '.env', 'value="importer"'):
            self.assertNotContains(page, texte)

    @override_settings(EMAIL_HOST_USER='',EMAIL_HOST_PASSWORD='',ALERT_EMAIL_TO='',
                       TELEGRAM_TOKEN='', TELEGRAM_CHAT_ID='')
    def test_interface_sans_import_meme_si_canaux_vides(self):
        page = self.client.get(self.url)
        self.assertContains(page,'À compléter',count=2)
        self.assertNotContains(page, 'type="file"')
        self.assertNotContains(page, '.env')
        self.assertNotContains(page, 'value="importer"')

    def test_pas_de_nom_dans_le_bandeau(self):
        for compte in (self.admin, self.autre):
            compte.first_name = "PrenomPrive"
            compte.last_name = "NomPrive"
            compte.username = "SessionPrivee" + str(compte.pk)
            compte.save()
            self.client.force_login(compte)
            for url in (['/', '/alertes/', '/admin/', '/incidents/', '/incident/archive/']
                        if compte.is_superuser else ['/']):
                page = self.client.get(url)
                self.assertEqual(page.status_code, 200)
                for valeur in (compte.username, compte.first_name, compte.last_name):
                    self.assertNotContains(page, valeur)

    def test_accueil_local_unique(self):
        self.client.logout()
        jeton = alertes.inviter(self.admin)
        val = {'invitation':jeton}
        self.assertEqual(self.client.post('/bienvenue/', val, REMOTE_ADDR='192.0.2.3').status_code,403)
        self.assertEqual(self.client.post('/bienvenue/', {'invitation':'incorrect'})['Location'],'/login/')
        self.assertEqual(self.client.post('/bienvenue/', val)['Location'],'/alertes/')
        self.assertEqual(self.client.get(self.url).status_code,200)
        self.client.logout()
        self.assertEqual(self.client.post('/bienvenue/', val)['Location'],'/login/')
        self.assertEqual(self.client.get(self.url).status_code,302)

    def test_profil_non_admin_et_admin_distant_refuses(self):
        self.assertEqual(self.client.get(self.url, REMOTE_ADDR='192.0.2.1').status_code,403)
        self.client.force_login(self.autre)
        self.assertEqual(self.client.get(self.url).status_code,403)
        self.assertEqual(self.client.post(self.url, {'action':'gmail'}).status_code,403)
        self.assertFalse(self.conf.exists())

    def test_csrf(self):
        c = Client(enforce_csrf_checks=True, HTTP_HOST='localhost',REMOTE_ADDR='127.0.0.1')
        c.force_login(self.admin)
        self.assertEqual(c.post(self.url, {'action':'gmail'}).status_code,403)

    def test_import_selectif_masquage_et_aucun_envoi(self):
        with patch('DHT.notifications.send_mail') as m, patch('telebot.TeleBot') as t:
            page = self.importer()
            self.assertFalse(m.called or t.called)
        self.assertContains(page,'Activé',count=2)
        self.assertNotContains(page,'mot simule')
        self.assertNotContains(page,'77:SansValeur')
        self.assertNotContains(page,'tp@example.invalid')
        self.assertNotIn('ne-pas-importer', self.conf.read_text(encoding='utf-8'))
        self.assertIn('no-store',page['Cache-Control'])
        self.assertEqual(reglages.lire().mot_gmail,'motsimule')

    def test_modele_vide_et_import_incomplet_non_destructifs(self):
        self.importer()
        avant = self.conf.read_bytes()
        for mauvais in [b'ALERT_NOTIFICATIONS_ENABLED=0\nTELEGRAM_TOKEN=\n',
                        b'EMAIL_HOST_PASSWORD=NE-PAS-AFFICHER',
                        b'TELEGRAM_TOKEN=bot\nTELEGRAM_CHAT_ID=99', b'\x00\xfe']:
            page = self.importer(mauvais)
            self.assertContains(page, 'retour error')
            self.assertNotContains(page, 'NE-PAS-AFFICHER')
            self.assertEqual(avant,self.conf.read_bytes())

    @override_settings(EMAIL_HOST_USER='',EMAIL_HOST_PASSWORD='',ALERT_EMAIL_TO='',
                       TELEGRAM_TOKEN='', TELEGRAM_CHAT_ID='')
    def test_saisie_progressive_et_pause(self):
        post={'action':'sauver','canal':'gmail','expediteur':'tp@example.invalid','mot_gmail':'abc def',
              'destinataires':'tp@example.invalid;test@example.invalid','actif':'1'}
        self.client.post(self.url,post)
        self.assertTrue(reglages.lire().gmail)
        self.assertFalse(reglages.lire().telegram)
        self.client.post(self.url,{'action':'sauver','canal':'telegram','jeton':'404:local','discussion':'-23','actif':'1'})
        self.client.post(self.url,{'action':'sauver','canal':'gmail'})
        conf = reglages.lire()
        self.assertEqual(conf.mot_gmail,'abcdef')
        self.assertTrue(conf.telegram)
        self.assertFalse(conf.gmail)

    @patch('telebot.TeleBot')
    @patch('DHT.notifications.send_mail',return_value=1)
    def test_deux_boutons_sans_creation_incident(self, mail, bot):
        self.importer()
        self.assertContains(self.client.post(self.url,{'action':'gmail'},follow=True),'Gmail a accepté')
        mail.assert_called_once()
        self.assertFalse(bot.called)
        self.assertContains(self.client.post(self.url,{'action':'telegram'},follow=True),'Telegram a accepté')
        bot.return_value.send_message.assert_called_once()
        self.assertEqual(Dht11.objects.count()+Incident.objects.count(),0)

    @patch('telebot.TeleBot')
    @patch('DHT.notifications.send_mail',side_effect=OSError('CONFIDENTIEL'))
    def test_echec_gmail_ne_bloque_ni_telegram_ni_la_base(self, mail, bot):
        self.importer()
        with self.assertLogs('DHT.notifications',level='WARNING') as logs:
            with self.captureOnCommitCallbacks(execute=True):
                for t in [5,9,10,7,1]:
                    enregistrer_mesure(t,48)
        self.assertEqual(Incident.objects.count(),2)
        self.assertEqual(Dht11.objects.count(),5)
        self.assertEqual(mail.call_count,2)
        self.assertEqual(bot.return_value.send_message.call_count,2)
        self.assertNotIn('CONFIDENTIEL',str(logs.output))

    @patch('telebot.TeleBot')
    @patch('DHT.notifications.send_mail')
    def test_mode_silencieux_meme_avec_fichier(self, mail, bot):
        self.importer()
        with override_settings(NOTIFICATIONS_SILENCIEUSES=True), self.captureOnCommitCallbacks(execute=True):
            enregistrer_mesure(10,50)
        self.assertFalse(mail.called or bot.called)

    @patch('telebot.TeleBot')
    @patch('DHT.notifications.send_mail')
    def test_echec_telegram_sans_exposer_le_jeton(self, mail, bot):
        self.importer()
        bot.side_effect = RuntimeError('77:SansValeur')
        with self.assertLogs('DHT.notifications',level='WARNING') as logs:
            page=self.client.post(self.url,{'action':'telegram'},follow=True)
        self.assertContains(page,'échec du test')
        self.assertNotContains(page,'77:SansValeur')
        self.assertNotIn('77:SansValeur',str(logs.output))
        self.assertFalse(mail.called)
