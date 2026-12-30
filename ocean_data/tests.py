from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from .models import MarineRecord, SpeciesGrowthCondition
from .screening import screen_species


class ScreeningTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', verbosity=0)

    def test_boundary_is_inclusive(self):
        self.assertEqual([m['name'] for m in screen_species(28, 20)], ['Demo profile A', 'Demo profile B'])
        match = screen_species(28, 20)[1]
        self.assertEqual((match['temperature_gap'], match['salinity_gap']), (2, 5))

    def test_no_match(self):
        self.assertEqual(screen_species(4, 0), [])

    def test_invalid_and_missing_inputs(self):
        url = reverse('recommend_species')
        for data in [{}, {'temp': 'nan', 'salinity': 20}, {'temp': 'inf', 'salinity': 20},
                     {'temp': 28, 'salinity': -1}, {'temp': 100, 'salinity': 20}]:
            with self.subTest(data=data):
                self.assertEqual(self.client.get(url, data).status_code, 400)

    def test_dashboard_has_explainable_match(self):
        response = self.client.get(reverse('home'), {'temperature': 28, 'salinity': 20})
        self.assertContains(response, '2 candidates')
        self.assertContains(response, 'salinity gap 5.0 ppt')
        self.assertContains(response, 'Synthetic software demo')

    def test_seed_idempotent(self):
        call_command('seed_demo', verbosity=0)
        self.assertEqual(SpeciesGrowthCondition.objects.count(), 4)


class WorkspaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.alice = User.objects.create_user('alice', password='A-good-password-123')
        cls.bob = User.objects.create_user('bob', password='A-good-password-456')

    def setUp(self):
        self.payload = {'location': 'Sample Bay', 'temperature': 28, 'salinity': 20}

    def test_auth_required_and_methods_enforced(self):
        self.assertEqual(self.client.post(reverse('add_record_api'), self.payload, content_type='application/json').status_code, 401)
        self.assertEqual(self.client.get(reverse('get_all_records')).status_code, 401)
        self.assertEqual(self.client.get(reverse('logout_api')).status_code, 405)
        self.assertEqual(self.client.get(reverse('add_record_api')).status_code, 405)

    def test_record_is_private_and_no_guessed_coordinates(self):
        self.client.force_login(self.alice)
        response = self.client.post(reverse('add_record_api'), self.payload, content_type='application/json')
        self.assertEqual(response.status_code, 201, response.content)
        record = MarineRecord.objects.get()
        self.assertIsNone(record.latitude)
        self.assertIsNone(record.longitude)
        self.assertEqual(record.owner, self.alice)
        self.assertEqual(record.status, 'WITHIN LIMITS')
        self.assertEqual(len(self.client.get(reverse('get_all_records')).json()), 1)
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse('get_all_records')).json(), [])
        self.assertNotContains(self.client.get(reverse('home')), 'Sample Bay')
        self.assertNotContains(self.client.get(reverse('export_records')), 'Sample Bay')

    def test_bad_observations_rejected(self):
        self.client.force_login(self.alice)
        for invalid in [{'temperature': 'nan'}, {'temperature': 100}, {'salinity': -1},
                        {'salinity': 'inf'}, {'lat': 12}, {'lat': 91, 'lng': 72},
                        {'location': ' '}, {'location': 'x' * 101}]:
            with self.subTest(invalid=invalid):
                response = self.client.post(reverse('add_record_api'), {**self.payload, **invalid}, content_type='application/json')
                self.assertEqual(response.status_code, 400)
        self.assertEqual(MarineRecord.objects.count(), 0)

    def test_malformed_json(self):
        self.client.force_login(self.alice)
        for body in ['{', '[]', '"text"']:
            self.assertEqual(self.client.post(reverse('add_record_api'), body, content_type='application/json').status_code, 400)

    def test_html_is_escaped_and_csv_formula_neutralized(self):
        self.client.force_login(self.alice)
        payload = {**self.payload, 'location': '<img src=x onerror=alert(1)>'}
        self.client.post(reverse('add_record_api'), payload, content_type='application/json')
        response = self.client.get(reverse('home'))
        self.assertNotContains(response, '<img src=x onerror=alert(1)>')
        self.assertContains(response, '&lt;img')
        self.client.post(reverse('add_record_api'), {**self.payload, 'location': '=2+2'}, content_type='application/json')
        self.assertContains(self.client.get(reverse('export_records')), "'=2+2")

    def test_samples_idempotent_and_chart_visible(self):
        self.client.force_login(self.alice)
        self.client.post(reverse('load_samples'))
        self.client.post(reverse('load_samples'))
        self.assertEqual(MarineRecord.objects.filter(is_sample=True, owner=self.alice).count(), 3)
        self.assertContains(self.client.get(reverse('home')), 'Observation coordinate plot')
        self.assertEqual(MarineRecord.objects.filter(status='REVIEW').count(), 2)

    def test_boundary_flag_not_safety(self):
        self.client.force_login(self.alice)
        self.client.post(reverse('add_record_api'), {**self.payload, 'temperature': 30, 'salinity': 40}, content_type='application/json')
        self.assertEqual(MarineRecord.objects.get().status, 'WITHIN LIMITS')

    def test_csrf_protects_write(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.alice)
        self.assertEqual(client.post(reverse('add_record_api'), self.payload, content_type='application/json').status_code, 403)
        client.get(reverse('home'))
        csrf = client.cookies['csrftoken'].value
        self.assertEqual(client.post(reverse('add_record_api'), self.payload, content_type='application/json',
                                     HTTP_X_CSRFTOKEN=csrf).status_code, 201)

    def test_signup_password_validation_and_session(self):
        url = reverse('signup_api')
        self.assertEqual(self.client.post(url, {'username': 'newbie', 'password': '123'}, content_type='application/json').status_code, 400)
        self.assertEqual(self.client.post(url, {'username': 'newbie', 'password': 'Strong-password-2026!'}, content_type='application/json').status_code, 201)
        self.assertEqual(self.client.get(reverse('get_all_records')).status_code, 200)
        self.assertEqual(self.client.post(reverse('logout_api')).status_code, 200)
        self.assertEqual(self.client.get(reverse('get_all_records')).status_code, 401)

    def test_server_rendered_form(self):
        self.client.force_login(self.alice)
        response = self.client.post(reverse('home'), self.payload, follow=True)
        self.assertContains(response, 'Observation saved')
        self.assertContains(response, 'Sample Bay')
