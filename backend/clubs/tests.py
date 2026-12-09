from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from app.models import User
from app.post_tests import PostHelpers

from .models import Club, Period, Subscription, Venue

TODAY = timezone.localdate()


class ClubsTestCase(PostHelpers, TestCase):
    path = '/api/events/'

    def setUp(self):
        super().setUp()
        self.club = Club.objects.create(name='Coding Club', about='We code.')
        self.club.managers.add(self.owner)
        self.lh1 = Venue.objects.create(name='LH1')

    def ok(self, *args, **kwargs):
        response = self.request(*args, **kwargs)
        self.assertLess(response.status_code, 300, response.content)
        return response.json() if response.content else None

    def subscribe(self, club=None, user=None, on=True):
        return self.request('put', f'clubs/{(club or self.club).pk}/subscribed/', {'on': on}, user or self.other)


class ClubTests(ClubsTestCase):
    def test_anyone_can_see_clubs(self):
        Club.objects.create(name='Hidden Club', hidden=True)
        clubs = self.ok('get', 'clubs/')
        self.assertEqual([club['name'] for club in clubs], ['Coding Club'])
        self.assertEqual(clubs[0]['manages'], False)
        self.assertEqual(self.ok('get', f'clubs/{self.club.pk}/')['about'], 'We code.')

    def test_managers_see_their_hidden_club(self):
        hidden = Club.objects.create(name='Hidden Club', hidden=True)
        hidden.managers.add(self.owner)
        self.assertEqual(len(self.ok('get', 'clubs/', user=self.owner)), 2)
        self.assertEqual(self.request('get', f'clubs/{hidden.pk}/', user=self.other).status_code, 404)

    def test_only_managers_change_a_club(self):
        self.assertEqual(self.request('patch', f'clubs/{self.club.pk}/', {'about': 'Hacked'}, self.other).status_code, 403)
        self.assertEqual(self.request('patch', f'clubs/{self.club.pk}/', {'about': 'Hacked'}).status_code, 401)
        club = self.ok('patch', f'clubs/{self.club.pk}/', {'about': 'We code a lot.', 'name': 'Renamed'}, self.owner)
        self.assertEqual((club['about'], club['name'], club['manages']), ('We code a lot.', 'Coding Club', True))

    def test_a_new_logo_replaces_the_old(self):
        url = f'clubs/{self.club.pk}/'
        self.ok('patch', url, {'logo': self.photo()}, self.owner, files=True)
        first = self.files()
        self.assertEqual(len(first), 1)
        self.ok('patch', url, {'logo': self.photo()}, self.owner, files=True)
        self.assertEqual(len(self.files()), 1)
        self.assertNotEqual(self.files(), first)
        response = self.request('patch', url, {'logo': self.photo(b'not a photo')}, self.owner, files=True)
        self.assertEqual(response.status_code, 400)
        self.club.refresh_from_db()
        with self.captureOnCommitCallbacks(execute=True):
            self.club.delete()
        self.assertEqual(self.files(), [])

    def test_managed_and_search(self):
        Club.objects.create(name='Chess Club')
        self.assertEqual([c['name'] for c in self.ok('get', 'clubs/?managed', user=self.owner)], ['Coding Club'])
        self.assertEqual(self.ok('get', 'clubs/?managed'), [])
        self.assertEqual([c['name'] for c in self.ok('get', 'clubs/?q=chess')], ['Chess Club'])


class SubscriptionTests(ClubsTestCase):
    def test_subscribing(self):
        self.assertEqual(self.subscribe().status_code, 204)
        self.assertEqual(self.subscribe().status_code, 204)
        club = self.ok('get', f'clubs/{self.club.pk}/', user=self.other)
        self.assertEqual((club['subscribed'], club['subscribers']), (True, 1))
        self.assertEqual(self.ok('get', 'clubs/?subscribed', user=self.other)[0]['id'], self.club.pk)
        self.assertEqual(self.ok('get', 'clubs/?subscribed', user=self.owner), [])
        self.assertEqual(self.subscribe(on=False).status_code, 204)
        self.assertFalse(Subscription.objects.exists())

    def test_needs_login_and_a_visible_club(self):
        self.assertEqual(self.request('put', f'clubs/{self.club.pk}/subscribed/', {'on': True}).status_code, 401)
        hidden = Club.objects.create(name='Hidden Club', hidden=True)
        self.assertEqual(self.subscribe(hidden).status_code, 404)


class LookupTests(ClubsTestCase):
    def test_venues_in_use(self):
        Venue.objects.create(name='Old hall', active=False)
        self.assertEqual(self.ok('get', 'venues/'), [{'id': self.lh1.pk, 'name': 'LH1'}])

    def test_periods_between_days(self):
        def make(name, start, end):
            Period.objects.create(name=name, kind=Period.EXAMS, first_day=TODAY + timedelta(start), last_day=TODAY + timedelta(end))
        make('Past', -20, -10)
        make('Now', -2, 3)
        make('Later', 40, 45)
        self.assertEqual([p['name'] for p in self.ok('get', 'periods/')], ['Now', 'Later'])
        query = f'periods/?from={TODAY + timedelta(-15)}&to={TODAY + timedelta(-1)}'
        self.assertEqual([p['name'] for p in self.ok('get', query)], ['Past', 'Now'])


class AdminTests(TestCase):
    def test_pages_open(self):
        admin = User.objects.create_superuser('admin@niser.ac.in', 'a-good-password', name='Admin')
        self.client.force_login(admin)
        club = Club.objects.create(name='Coding Club')
        for page in ('clubs/club/', 'clubs/club/add/', f'clubs/club/{club.pk}/change/', 'clubs/venue/', 'clubs/period/', 'clubs/period/add/'):
            with self.subTest(page):
                self.assertEqual(self.client.get(f'/admin/{page}').status_code, 200)
