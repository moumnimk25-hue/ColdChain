from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from .models import Incident, Operateur, Dht11
from .services import enregistrer_mesure, role_visible


@override_settings(ALERTES_LOCALES=None, ALERT_NOTIFICATIONS_ENABLED=False, SENSOR_API_KEY='')
class TestSupervision(TestCase):
    def test_temperature_normale_n_ouvre_pas_incident(self):
        for temp in (2, 5, 8):
            enregistrer_mesure(temp, 45, source='test')
        self.assertEqual(Incident.objects.count(), 0)
        self.assertEqual(Dht11.objects.count(), 3)

    def test_incident_ouverture_extremes_et_cloture(self):
        enregistrer_mesure(9, 50, source='test')
        self.assertEqual(Incident.objects.filter(en_cours=True).count(), 1)
        enregistrer_mesure(12, 60, source='test')
        enregistrer_mesure(1, 50, source='test')
        incident = Incident.objects.get()
        self.assertEqual(incident.compteur_anomalies, 3)
        self.assertEqual(incident.temperature_min, 1)
        self.assertEqual(incident.temperature_max, 12)
        enregistrer_mesure(6, 50, source='test')
        incident.refresh_from_db()
        self.assertFalse(incident.en_cours)
        self.assertIsNotNone(incident.fin)
        self.assertIsNotNone(incident.duree)
        self.assertEqual(Incident.objects.count(), 1)

    def test_escalade(self):
        enregistrer_mesure(9, 50)
        incident = Incident.objects.get()
        self.assertTrue(role_visible(incident, 'TECH'))
        self.assertFalse(role_visible(incident, 'MANAGER'))
        for _ in range(3):
            enregistrer_mesure(10, 50)
        incident.refresh_from_db()
        self.assertTrue(role_visible(incident, 'MANAGER'))
        self.assertFalse(role_visible(incident, 'CEO'))
        for _ in range(3):
            enregistrer_mesure(11, 50)
        incident.refresh_from_db()
        self.assertTrue(role_visible(incident, 'CEO'))

    def test_api_post_cree_mesure_et_get_protegee(self):
        response = self.client.post('/api/post', {'temp': 5, 'hum': 65})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.get('/api/get').status_code, 403)
        user = get_user_model().objects.create_user('lecteur', password='BellesMers2026!')
        self.client.force_login(user)
        self.assertEqual(self.client.get('/api/get').status_code, 200)

    def test_lecture_page_protegee(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response.url)

    def test_accuse_reception_independant_et_immuable(self):
        User = get_user_model()
        tech = User.objects.create_user('tech', password='BellesMers2026!')
        manager = User.objects.create_user('manager', password='BellesMers2026!')
        Operateur.objects.create(user=tech, role='TECH')
        Operateur.objects.create(user=manager, role='MANAGER')
        enregistrer_mesure(9, 50)
        incident = Incident.objects.get()
        self.client.force_login(manager)
        self.assertEqual(self.client.post(f'/incidents/{incident.pk}/ack/', {'message':'Trop tot'}).status_code, 403)
        self.client.force_login(tech)
        self.assertEqual(self.client.post(f'/incidents/{incident.pk}/ack/', {'message':'Intervention prevue'}).status_code, 302)
        self.assertEqual(self.client.post(f'/incidents/{incident.pk}/ack/', {'message':'Ecraser'}).status_code, 403)
        for _ in range(3):
            enregistrer_mesure(9, 50)
        self.client.force_login(manager)
        self.assertEqual(self.client.post(f'/incidents/{incident.pk}/ack/', {'message':'Manager informe'}).status_code, 302)
        incident.refresh_from_db()
        self.assertTrue(incident.ack1)
        self.assertTrue(incident.ack2)
        self.assertFalse(incident.ack3)
        self.assertEqual(incident.message1, 'Intervention prevue')
        self.assertEqual(incident.message2, 'Manager informe')
        self.assertTrue(incident.en_cours)

    def test_valeurs_invalides_refusees(self):
        response = self.client.post('/api/post', {'temp': 250, 'hum': 61})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Dht11.objects.count(), 0)

    def test_pas_de_second_incident_tant_que_premier_ouvert(self):
        for temp in [9, 10, 11]:
            enregistrer_mesure(temp, 60)
        self.assertEqual(Incident.objects.count(), 1)
        enregistrer_mesure(6, 60)
        enregistrer_mesure(1, 60)
        self.assertEqual(Incident.objects.count(), 2)
