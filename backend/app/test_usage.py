from datetime import date
from unittest import mock

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone

from .models import Usage, User
from .usage import period_start
from .views import UsageThrottle


def seen(client, sections, platform='web', version='', **headers):
    return client.post('/api/app/seen/', {'platform': platform, 'version': version, 'sections': sections},
                       content_type='application/json', headers=headers)


def counts():
    return {(u.period, u.section, u.platform, u.version): u.count for u in Usage.objects.all()}


class UsageTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_counts_each_new_period_once_per_call(self):
        everything = ['day', 'week', 'month']
        self.assertEqual(seen(self.client, {'app': everything, 'archive': everything}).status_code, 204)
        seen(self.client, {'app': ['day'], 'mess': ['day', 'day']})
        seen(self.client, {'app': ['day']}, platform='android', version='7')
        self.assertEqual(counts(), {
            ('day', 'app', 'web', ''): 2, ('week', 'app', 'web', ''): 1, ('month', 'app', 'web', ''): 1,
            ('day', 'archive', 'web', ''): 1, ('week', 'archive', 'web', ''): 1, ('month', 'archive', 'web', ''): 1,
            ('day', 'mess', 'web', ''): 1, ('day', 'app', 'android', '7'): 1,
        })

    def test_periods_start_on_the_day_its_monday_and_the_first(self):
        thursday = date(2026, 12, 10)
        self.assertEqual(period_start('day', thursday), thursday)
        self.assertEqual(period_start('week', thursday), date(2026, 12, 7))
        self.assertEqual(period_start('month', thursday), date(2026, 12, 1))
        seen(self.client, {'app': ['week']})
        self.assertEqual(Usage.objects.get().start, period_start('week', timezone.localdate()))

    def test_rejects_what_it_doesnt_know(self):
        for sections, platform, version in (
            ({'admin': ['day']}, 'web', ''),
            ({'app': ['year']}, 'web', ''),
            ({}, 'web', ''),
            ({'app': ['day'], 'mess': ['day'], 'lnf': ['day']}, 'web', ''),
            ({'app': ['day']}, 'ios', ''),
            ({'app': ['day']}, 'android', '1.0; DROP'),
        ):
            with self.subTest(sections=sections, platform=platform, version=version):
                self.assertEqual(seen(self.client, sections, platform, version).status_code, 400)
        self.assertFalse(Usage.objects.exists())

    def test_never_reads_who_is_logged_in(self):
        with mock.patch('knox.auth.TokenAuthentication.authenticate') as authenticate:
            response = seen(self.client, {'app': ['day']}, authorization='Token not-a-real-token')
        self.assertEqual(response.status_code, 204)
        authenticate.assert_not_called()

    def test_is_limited_by_address(self):
        with mock.patch.object(UsageThrottle, 'rate', '2/hour'):
            codes = [seen(self.client, {'app': ['day']}).status_code for _ in range(3)]
        self.assertEqual(codes, [204, 204, 429])

    def test_only_superusers_can_see_it(self):
        seen(self.client, {'app': ['day']})
        staff = User.objects.create_user('staff@niser.ac.in', 'a-good-password', name='Staff', is_staff=True)
        staff.user_permissions.set([])
        self.client.force_login(staff)
        self.assertEqual(self.client.get('/admin/app/usage/').status_code, 403)
        admin = User.objects.create_superuser('admin@niser.ac.in', 'a-good-password', name='Admin')
        self.client.force_login(admin)
        self.assertEqual(self.client.get('/admin/app/usage/').status_code, 200)
        row = Usage.objects.get()
        self.assertEqual(self.client.get(f'/admin/app/usage/{row.pk}/change/').status_code, 200)
        self.client.post(f'/admin/app/usage/{row.pk}/change/', {'count': 99})
        self.client.post(f'/admin/app/usage/{row.pk}/delete/', {'post': 'yes'})
        self.assertEqual(Usage.objects.get().count, 1)
