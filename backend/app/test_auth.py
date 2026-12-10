import re
from datetime import timedelta
from smtplib import SMTPException
from unittest.mock import patch

from django.core import mail
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from knox.models import get_token_model

from .models import Batch, EmailCode, Profile, School, User

EMAIL = 'student@niser.ac.in'
PASSWORD = 'correct-horse-7'
DETAILS = {'name': 'A Student', 'email': EMAIL, 'password': PASSWORD}


class AuthTestCase(TestCase):
    def setUp(self):
        cache.clear()

    def post(self, path, data, token=None):
        headers = {'authorization': f'Token {token}'} if token else {}
        return self.client.post(f'/api/auth/{path}/', data, content_type='application/json', headers=headers)

    def me(self, token):
        return self.client.get('/api/auth/me/', headers={'authorization': f'Token {token}'})

    def last_code(self):
        return re.search(r'\d{6}', mail.outbox[-1].body)[0]

    def wrong_code(self):
        return f'{(int(self.last_code()) + 1) % 1_000_000:06}'


class SignupTests(AuthTestCase):
    def confirm(self, code, **changes):
        return self.post('signup/confirm', {**DETAILS, 'code': code, **changes})

    def test_sign_up(self):
        self.assertEqual(self.post('signup', DETAILS).status_code, 204)
        self.assertFalse(User.objects.exists())
        self.assertEqual(mail.outbox[0].to, [EMAIL])

        response = self.confirm(self.last_code())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.me(response.json()['token']).json()['email'], EMAIL)
        self.assertEqual(User.objects.get().profile.user.name, 'A Student')

    def test_only_niser_addresses(self):
        for email in ('a@gmail.com', 'a@niser.ac.in.evil.com', 'a@evilniser.ac.in', 'a@x.niser.ac.in'):
            with self.subTest(email):
                response = self.post('signup', {**DETAILS, 'email': email})
                self.assertEqual(response.status_code, 400)
                self.assertIn('email', response.json())
        self.assertEqual(mail.outbox, [])

    def test_the_second_step_checks_the_address_too(self):
        code = EmailCode.issue('a@gmail.com', EmailCode.SIGNUP)
        self.assertEqual(self.confirm(code, email='a@gmail.com').status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_weak_password(self):
        response = self.post('signup', {**DETAILS, 'password': 'password'})
        self.assertIn('password', response.json())

    def test_wrong_code(self):
        self.post('signup', DETAILS)
        self.assertIn('code', self.confirm(self.wrong_code()).json())
        self.assertFalse(User.objects.exists())

    def test_expired_code(self):
        self.post('signup', DETAILS)
        EmailCode.objects.update(created=timezone.now() - timedelta(minutes=16))
        self.assertEqual(self.confirm(self.last_code()).status_code, 400)

    def test_code_works_once(self):
        self.post('signup', DETAILS)
        self.confirm(self.last_code())
        self.assertEqual(self.confirm(self.last_code()).status_code, 400)

    def test_right_code_fails_after_too_many_guesses(self):
        self.post('signup', DETAILS)
        for _ in range(5):
            self.confirm(self.wrong_code())
        self.assertEqual(self.confirm(self.last_code()).status_code, 400)

    def test_a_new_code_replaces_the_old_one(self):
        with patch('app.models.secrets.randbelow', side_effect=[111111, 222222]):
            self.post('signup', DETAILS)
            self.post('signup', DETAILS)
        self.assertEqual(self.confirm('111111').status_code, 400)
        self.assertEqual(self.confirm('222222').status_code, 200)

    def test_code_is_for_one_address_only(self):
        self.post('signup', DETAILS)
        self.assertEqual(self.confirm(self.last_code(), email='other@niser.ac.in').status_code, 400)

    def test_weak_password_at_the_second_step_does_not_waste_the_code(self):
        self.post('signup', DETAILS)
        self.assertEqual(self.confirm(self.last_code(), password='123').status_code, 400)
        self.assertEqual(self.confirm(self.last_code()).status_code, 200)

    def test_an_existing_account_is_neither_revealed_nor_changed(self):
        User.objects.create_user(EMAIL, 'the-original-pw-1', name='Original')
        response = self.post('signup', {**DETAILS, 'email': EMAIL.upper()})
        self.assertEqual((response.status_code, response.content), (204, b''))
        self.assertIsNone(re.search(r'\d{6}', mail.outbox[0].body))
        self.assertTrue(User.objects.get().check_password('the-original-pw-1'))

    def test_codes_are_limited_per_address(self):
        statuses = [self.post('signup', DETAILS).status_code for _ in range(6)]
        self.assertEqual(statuses, [204] * 5 + [429])
        # Resets count towards the same limit, but other people don't.
        self.assertEqual(self.post('reset', {'email': EMAIL}).status_code, 429)
        self.assertEqual(self.post('reset', {'email': 'other@niser.ac.in'}).status_code, 204)

    def test_mistakes_in_the_form_do_not_count_towards_the_limit(self):
        for _ in range(6):
            self.post('signup', {**DETAILS, 'password': '123'})
        self.assertEqual(self.post('signup', DETAILS).status_code, 204)

    def test_mail_server_failure(self):
        with patch('app.auth.send_mail', side_effect=SMTPException), self.assertLogs('app.auth'):
            self.assertEqual(self.post('signup', DETAILS).status_code, 503)

    def test_malformed_requests(self):
        for path in ('signup', 'signup/confirm', 'reset', 'reset/confirm', 'login'):
            for body in ('[]', '"x"', '{', '{"email": ["x"], "password": {}}'):
                with self.subTest(path=path, body=body):
                    self.assertEqual(self.post(path, body).status_code, 400)


class LoginTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(EMAIL, PASSWORD, name='A Student')

    def login(self, email=EMAIL, password=PASSWORD):
        return self.post('login', {'email': email, 'password': password})

    def test_log_in_and_out(self):
        first, second = self.login().json()['token'], self.login(EMAIL.upper()).json()['token']
        self.assertEqual(self.me(first).json(), {
            'id': self.user.pk, 'name': 'A Student', 'email': EMAIL, 'batch': None, 'school': '',
        })
        self.assertEqual(self.post('logout', {}, first).status_code, 204)
        self.assertEqual(self.me(first).status_code, 401)
        self.assertEqual(self.me(second).status_code, 200)

    def test_wrong_details_all_look_the_same(self):
        User.objects.create_user('banned@niser.ac.in', PASSWORD, name='Banned', is_active=False)
        responses = [
            self.login(password='wrong'),
            self.login('nobody@niser.ac.in'),
            self.login('banned@niser.ac.in'),
        ]
        self.assertEqual({(r.status_code, r.content) for r in responses},
                         {(400, b'{"detail":"Wrong email or password."}')})

    def test_deactivating_a_user_logs_them_out(self):
        token = self.login().json()['token']
        User.objects.update(is_active=False)
        self.assertEqual(self.me(token).status_code, 401)

    def test_logging_in_with_an_expired_token_in_hand(self):
        response = self.post('login', {'email': EMAIL, 'password': PASSWORD}, token='0' * 64)
        self.assertEqual(response.status_code, 200)

    def test_guessing_is_limited(self):
        statuses = [self.login(password='wrong').status_code for _ in range(11)]
        self.assertEqual(statuses, [400] * 10 + [429])
        self.assertEqual(self.login('other@niser.ac.in').status_code, 400)

    def test_me_needs_login(self):
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)
        self.assertEqual(self.client.patch('/api/auth/me/', {'batch': 2023}, content_type='application/json').status_code, 401)


class ProfileTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        self.user = User.objects.create_user(EMAIL, password=PASSWORD, name='A Student')
        _, self.token = get_token_model().objects.create(self.user)
        School.objects.create(abbr='SPS', name='School of Physical Sciences', appr=True)

    def patch(self, data):
        return self.client.patch('/api/auth/me/', data, content_type='application/json',
                                 headers={'authorization': f'Token {self.token}'})

    def test_batch_and_school_start_unset(self):
        data = self.me(self.token).json()
        self.assertEqual((data['name'], data['batch'], data['school']), ('A Student', None, ''))

    def test_setting_and_clearing_them(self):
        response = self.patch({'batch': 2023, 'school': 'sps'})
        self.assertEqual((response.json()['batch'], response.json()['school']), (2023, 'SPS'))
        profile = Profile.objects.get(user=self.user)
        self.assertEqual((profile.batch.name, profile.school.abbr), (23, 'SPS'))
        # One at a time leaves the other.
        self.assertEqual(self.patch({'batch': None}).json()['school'], 'SPS')
        data = self.patch({'school': ''}).json()
        self.assertEqual((data['batch'], data['school']), (None, ''))

    def test_batches_are_shared(self):
        Batch.objects.create(name=23)
        self.patch({'batch': 2023})
        self.assertEqual(Batch.objects.count(), 1)

    def test_rejects_unknown_years_and_schools(self):
        next_year = timezone.localdate().year + 1
        for data in ({'batch': 2006}, {'batch': next_year}, {'batch': 'soon'}, {'school': 'XYZ'}):
            with self.subTest(data):
                self.assertEqual(self.patch(data).status_code, 400)
        self.assertIsNone(Profile.objects.get(user=self.user).batch)


class ResetTests(AuthTestCase):
    def setUp(self):
        super().setUp()
        # Migrated archive accounts may not have a NISER address.
        self.user = User.objects.create_user('old@example.com', PASSWORD, name='Old')

    def confirm(self, code, email='old@example.com', password='brand-new-pw-9'):
        return self.post('reset/confirm', {'email': email, 'code': code, 'password': password})

    def test_reset(self):
        old = self.post('login', {'email': 'old@example.com', 'password': PASSWORD}).json()['token']
        self.post('reset', {'email': 'OLD@example.com'})
        response = self.confirm(self.last_code())
        self.assertEqual(self.me(response.json()['token']).status_code, 200)
        self.assertEqual(self.me(old).status_code, 401)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('brand-new-pw-9'))

    def test_unknown_and_deactivated_addresses_get_no_email(self):
        User.objects.create_user('banned@niser.ac.in', PASSWORD, name='Banned', is_active=False)
        for email in ('nobody@niser.ac.in', 'banned@niser.ac.in'):
            self.assertEqual(self.post('reset', {'email': email}).status_code, 204)
        self.assertEqual(mail.outbox, [])

    def test_wrong_code(self):
        self.post('reset', {'email': 'old@example.com'})
        self.assertEqual(self.confirm(self.wrong_code()).status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_a_signup_code_cannot_reset_a_password(self):
        code = EmailCode.issue('old@example.com', EmailCode.SIGNUP)
        self.assertEqual(self.confirm(code).status_code, 400)

    def test_codes_are_not_stored_in_plain_text(self):
        self.post('reset', {'email': 'old@example.com'})
        self.assertNotIn(self.last_code(), str(EmailCode.objects.values().get()))
