from pathlib import Path

from django.conf import settings
from django.contrib.auth import authenticate
from django.test import TestCase, override_settings

from archive.models import gen_file_name

from .models import User


class UserTests(TestCase):
    def test_email_is_lowercased_and_login_ignores_case(self):
        user = User.objects.create_user('Some.One@NISER.ac.in', 'a-good-password', name='Some One')
        self.assertEqual(user.email, 'some.one@niser.ac.in')
        self.assertEqual(
            authenticate(email='SOME.one@niser.ac.in', password='a-good-password'), user
        )

    def test_superuser_can_open_every_admin_page(self):
        admin = User.objects.create_superuser('admin@niser.ac.in', 'a-good-password', name='Admin')
        self.client.force_login(admin)
        for page in ('', 'app/user/', 'app/user/add/', f'app/user/{admin.pk}/change/',
                     'app/course/', 'app/profile/', 'app/school/', 'app/batch/', 'app/usage/'):
            with self.subTest(page):
                self.assertEqual(self.client.get(f'/admin/{page}').status_code, 200)

    def test_admin_can_add_a_user(self):
        admin = User.objects.create_superuser('admin@niser.ac.in', 'a-good-password', name='Admin')
        self.client.force_login(admin)
        self.client.post('/admin/app/user/add/', {
            'email': 'New@niser.ac.in', 'name': 'New',
            'password1': 'kf83-Lqpz-11', 'password2': 'kf83-Lqpz-11',
        })
        self.assertTrue(User.objects.get(email='new@niser.ac.in').check_password('kf83-Lqpz-11'))


class UploadTests(TestCase):
    def test_uploads_are_kept_out_of_the_build_output(self):
        media, static = Path(settings.MEDIA_ROOT), Path(settings.STATIC_ROOT)
        self.assertFalse(media.is_relative_to(static) or static.is_relative_to(media))

    def test_archive_file_names(self):
        self.assertRegex(gen_file_name(None, 'Mid Sem.PDF'), r'^arc/files/[A-Za-z]+\.pdf$')
        self.assertRegex(gen_file_name(None, 'no-extension'), r'^arc/files/[A-Za-z]+$')


class ApiTests(TestCase):
    def test_health(self):
        self.assertEqual(self.client.get('/api/health/').json(), {'status': 'ok'})

    @override_settings(ALLOWED_HOSTS=['10.0.0.5'])
    def test_app_info_names_the_address_it_was_asked_at(self):
        self.assertEqual(self.client.get('/api/app/', HTTP_HOST='10.0.0.5:8080').json(), {
            'server': 'http://10.0.0.5:8080', 'latest_apk': 0, 'apk_url': '',
        })

    @override_settings(APP_URL='http://10.0.0.9', APK_VERSION=3)
    def test_app_info_names_where_the_server_moved_and_the_newest_apk(self):
        self.assertEqual(self.client.get('/api/app/').json(), {
            'server': 'http://10.0.0.9', 'latest_apk': 3, 'apk_url': 'http://10.0.0.9/downloads/niser-app.apk',
        })

    @override_settings(APK_VERSION=3, APK_URL='https://example.org/app.apk')
    def test_app_info_keeps_a_full_apk_address(self):
        self.assertEqual(self.client.get('/api/app/').json()['apk_url'], 'https://example.org/app.apk')

    def test_app_info_ignores_an_expired_token(self):
        response = self.client.get('/api/app/', headers={'authorization': 'Token not-a-real-token'})
        self.assertEqual(response.status_code, 200)

    def test_only_the_android_app_may_call_from_another_origin(self):
        for origin, allowed in (('http://localhost', True), ('http://example.com', False)):
            response = self.client.get('/api/health/', headers={'origin': origin})
            self.assertEqual('access-control-allow-origin' in response.headers, allowed)
