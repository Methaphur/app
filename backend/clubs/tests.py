from datetime import datetime, time, timedelta
from datetime import timezone as dt_timezone

from django.test import TestCase
from django.utils import timezone

from app.models import User
from app.post_tests import PostHelpers

from .ics import escape, fold
from .models import Club, Event, Interest, Period, Series, Subscription, Venue

TODAY = timezone.localdate()


def at(days, hour=18, minute=0):
    """A time, as the app sends it."""
    return timezone.make_aware(datetime.combine(TODAY + timedelta(days=days), time(hour, minute))).isoformat()


DETAILS = {'title': 'Intro to Rust', 'category': 'Workshop', 'description': 'Bring a laptop.', 'place': ''}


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

    def event(self, days=3, hours=(18, 20), user=None, **changes):
        """Posts an event, `days` from today, and gives its id."""
        data = {
            **DETAILS, 'club': self.club.pk, 'venue': self.lh1.pk,
            'start': at(days, hours[0]), 'end': at(days, hours[1]), **changes,
        }
        return self.ok('post', '', {k: v for k, v in data.items() if v is not None}, user or self.owner)['id']

    def edit(self, pk, user=None, query='', **changes):
        return self.request('patch', f'{pk}/{query}', changes, user or self.owner)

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
        start = timezone.now() + timedelta(days=1)
        event = Event.objects.create(club=club, title='Talk', category='Talk', place='LH1', start=start, end=start + timedelta(hours=1))
        for page in ('clubs/club/', 'clubs/club/add/', f'clubs/club/{club.pk}/change/', 'clubs/venue/', 'clubs/period/',
                     'clubs/period/add/', 'clubs/event/', f'clubs/event/{event.pk}/change/'):
            with self.subTest(page):
                self.assertEqual(self.client.get(f'/admin/{page}').status_code, 200)


class EventTests(ClubsTestCase):
    def test_managers_post_events_that_anyone_sees(self):
        pk = self.event()
        event = self.ok('get', f'{pk}/')
        self.assertEqual(
            {name: event[name] for name in ('title', 'club_name', 'venue_name', 'manages', 'interest_count', 'series')},
            {'title': 'Intro to Rust', 'club_name': 'Coding Club', 'venue_name': 'LH1', 'manages': False,
             'interest_count': 0, 'series': None},
        )
        self.assertTrue(self.ok('get', f'{pk}/', user=self.owner)['manages'])
        self.assertEqual(Event.objects.get().created_by, self.owner)
        self.assertEqual([each['id'] for each in self.ok('get', '')['results']], [pk])

    def test_only_managers_post(self):
        data = {**DETAILS, 'club': self.club.pk, 'venue': self.lh1.pk, 'start': at(3), 'end': at(3, 20)}
        self.assertEqual(self.request('post', '', data).status_code, 401)
        response = self.request('post', '', data, self.other)
        self.assertEqual((response.status_code, list(response.json())), (400, ['club']))
        self.assertFalse(Event.objects.exists())

    def test_what_makes_sense(self):
        for changes, field in (
            ({'end': at(3, 17)}, 'end'),
            ({'end': at(3, 18)}, 'end'),
            ({'end': at(18)}, 'end'),
            ({'start': at(-1), 'end': at(-1, 20)}, 'start'),
            ({'venue': None, 'place': ' '}, 'place'),
            ({'repeat': 'weekly'}, 'until'),
            ({'repeat': 'weekly', 'until': str(TODAY)}, 'until'),
            ({'repeat': 'weekly', 'until': str(TODAY + timedelta(days=200))}, 'until'),
            ({'category': 'Party'}, 'category'),
        ):
            with self.subTest(changes):
                data = {**DETAILS, 'club': self.club.pk, 'venue': self.lh1.pk, 'start': at(3), 'end': at(3, 20), **changes}
                response = self.request('post', '', data, self.owner)
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.json())
        Venue.objects.create(name='Old hall', active=False)
        response = self.request('post', '', {**DETAILS, 'club': self.club.pk, 'venue': Venue.objects.get(name='Old hall').pk,
                                             'start': at(3), 'end': at(3, 20)}, self.owner)
        self.assertIn('venue', response.json())
        self.assertFalse(Event.objects.exists())

    def test_somewhere_else(self):
        pk = self.event(venue=None, place='Football ground')
        event = self.ok('get', f'{pk}/')
        self.assertEqual((event['venue_name'], event['place']), (None, 'Football ground'))

    def test_only_managers_edit_and_not_once_over(self):
        pk = self.event()
        self.assertEqual(self.edit(pk, self.other, title='Mine now').status_code, 403)
        self.assertEqual(self.edit(pk, club=Club.objects.create(name='Other club').pk).status_code, 400)
        self.assertEqual(self.edit(pk, title='Intro to Go').status_code, 200)
        Event.objects.filter(pk=pk).update(start=timezone.now() - timedelta(hours=3), end=timezone.now() - timedelta(hours=1))
        self.assertEqual(self.edit(pk, title='Intro to Zig').status_code, 400)
        self.assertEqual(Event.objects.get().title, 'Intro to Go')

    def test_started_can_still_be_edited(self):
        pk = self.event()
        Event.objects.filter(pk=pk).update(start=timezone.now() - timedelta(hours=1))
        self.assertEqual(self.edit(pk, title='Running late').status_code, 200)

    def test_no_deleting(self):
        pk = self.event()
        self.assertEqual(self.request('delete', f'{pk}/', user=self.owner).status_code, 405)

    def test_changes_that_matter_tell_calendars(self):
        pk = self.event()
        self.edit(pk, title='Intro to Go', description='No laptop needed')
        self.assertEqual(Event.objects.get().sequence, 0)
        self.edit(pk, start=at(4), end=at(4, 20))
        self.edit(pk, cancelled=True)
        self.assertEqual(Event.objects.get().sequence, 2)

    def test_hidden(self):
        pk = self.event()
        Event.objects.update(hidden=True)
        self.assertEqual(self.request('get', f'{pk}/', user=self.other).status_code, 404)
        self.assertEqual(self.request('get', f'{pk}/', user=self.owner).status_code, 200)
        Event.objects.update(hidden=False)
        Club.objects.update(hidden=True)
        self.assertEqual(self.ok('get', '')['results'], [])

    def test_lists(self):
        soon, later = self.event(1), self.event(10)
        chess = Club.objects.create(name='Chess Club')
        chess.managers.add(self.other)
        theirs = self.event(5, club=chess.pk, user=self.other, category='Competition', title='Blitz')
        over = Event.objects.create(club=self.club, title='Old', category='Talk', place='LH2',
                                    start=timezone.now() - timedelta(days=2), end=timezone.now() - timedelta(days=2) + timedelta(hours=1))

        def listed(query='', user=None):
            response = self.ok('get', query, user=user)
            return [each['id'] for each in (response if isinstance(response, list) else response['results'])]

        self.assertEqual(listed(), [soon, theirs, later])
        self.assertEqual(listed('?past'), [over.pk])
        self.assertEqual(listed(f'?club={chess.pk}'), [theirs])
        self.assertEqual(listed('?category=Competition'), [theirs])
        self.assertEqual(listed('?q=blitz'), [theirs])
        self.assertEqual(listed('?q=chess'), [theirs])
        self.assertEqual(listed('?managed', self.other), [theirs])
        self.subscribe(chess, self.owner)
        self.assertEqual(listed('?subscribed', self.owner), [theirs])
        self.assertEqual(listed(f'?from={TODAY}&to={TODAY + timedelta(days=6)}'), [soon, theirs])
        self.assertEqual(listed(f'?from={TODAY - timedelta(days=3)}&to={TODAY}'), [over.pk])
        for query in ('?from=2026-01-01', f'?from={TODAY}&to={TODAY + timedelta(days=90)}', '?from=x&to=y'):
            with self.subTest(query):
                self.assertEqual(self.request('get', query).status_code, 400)
        self.assertEqual(self.ok('get', f'clubs/{self.club.pk}/')['upcoming'], 2)

    def test_poster(self):
        pk = self.ok('post', '', {**DETAILS, 'club': self.club.pk, 'venue': self.lh1.pk, 'start': at(3), 'end': at(3, 20),
                                  'poster': self.photo()}, self.owner, files=True)['id']
        self.assertTrue(self.ok('get', f'{pk}/')['poster'].endswith('.jpg'))
        first = self.files()
        self.request('patch', f'{pk}/', {'poster': self.photo()}, self.owner, files=True)
        self.assertEqual(len(self.files()), 1)
        self.assertNotEqual(self.files(), first)


class SeriesTests(ClubsTestCase):
    def make_series(self, repeat='weekly', weeks=4):
        return self.event(repeat=repeat, until=str(TODAY + timedelta(days=3 + 7 * weeks)))

    def test_each_time_is_an_event(self):
        pk = self.make_series()
        events = Event.objects.order_by('start')
        self.assertEqual(events.count(), 5)
        self.assertEqual(events[0].pk, pk)
        self.assertEqual([round((e.start - events[0].start).days) for e in events], [0, 7, 14, 21, 28])
        self.assertEqual(Series.objects.get().repeat, 'weekly')
        self.assertEqual(self.ok('get', f'{pk}/')['series']['repeat'], 'weekly')
        self.make_series('fortnightly')
        self.assertEqual(Event.objects.count(), 5 + 3)

    def test_share_a_poster(self):
        self.ok('post', '', {**DETAILS, 'club': self.club.pk, 'venue': self.lh1.pk, 'start': at(3), 'end': at(3, 20),
                             'repeat': 'weekly', 'until': str(TODAY + timedelta(days=17)), 'poster': self.photo()},
                self.owner, files=True)
        self.assertEqual(len(self.files()), 1)
        self.assertEqual(len({e.poster.name for e in Event.objects.all()}), 1)
        with self.captureOnCommitCallbacks(execute=True):
            Event.objects.first().delete()
        self.assertEqual(len(self.files()), 1)
        with self.captureOnCommitCallbacks(execute=True):
            for event in Event.objects.all():
                event.delete()
        self.assertEqual(self.files(), [])

    def test_change_one_or_the_rest(self):
        self.make_series()
        first, second, *rest = Event.objects.order_by('start')
        self.assertEqual(self.edit(second.pk, title='Special').status_code, 200)
        self.assertEqual(list(Event.objects.values_list('title', flat=True)).count('Special'), 1)

        later = (second.start + timedelta(hours=1)).isoformat()
        response = self.edit(second.pk, query='?scope=upcoming', title='Moved', start=later,
                             end=(second.end + timedelta(hours=1)).isoformat())
        self.assertEqual(response.status_code, 200)
        events = list(Event.objects.order_by('start'))
        self.assertEqual([e.title for e in events], ['Intro to Rust', 'Moved', 'Moved', 'Moved', 'Moved'])
        self.assertEqual(events[0].start, first.start)
        for old, new in zip(rest, events[2:]):
            self.assertEqual(new.start - old.start, timedelta(hours=1))
            self.assertEqual(new.sequence, 1)

        self.edit(events[3].pk, query='?scope=upcoming', cancelled=True)
        self.assertEqual([e.cancelled for e in Event.objects.order_by('start')], [False, False, False, True, True])


class InterestTests(ClubsTestCase):
    def test_interested(self):
        pk = self.event()
        url = f'{pk}/interested/'
        self.assertEqual(self.request('put', url, {'on': True}).status_code, 401)
        for _ in range(2):
            self.assertEqual(self.request('put', url, {'on': True}, self.other).status_code, 204)
        event = self.ok('get', f'{pk}/', user=self.other)
        self.assertEqual((event['interested'], event['interest_count']), (True, 1))
        self.assertEqual([e['id'] for e in self.ok('get', '?interested', user=self.other)['results']], [pk])
        self.assertEqual(self.ok('get', '?interested', user=self.owner)['results'], [])
        self.request('put', url, {'on': False}, self.other)
        self.assertFalse(Interest.objects.exists())


class ClashTests(ClubsTestCase):
    def clashes(self, start, end, **params):
        query = '&'.join(f'{k}={v}' for k, v in {'start': start, 'end': end, **params}.items())
        return self.ok('get', f'clashes/?{query.replace("+", "%2B")}')

    def test_at_the_same_time(self):
        lh2 = Venue.objects.create(name='LH2')
        chess = Club.objects.create(name='Chess Club')
        chess.managers.add(self.owner)
        same = self.event(3, (18, 20))
        elsewhere = self.event(3, (19, 21), venue=lh2.pk, club=chess.pk)
        self.event(3, (20, 22))  # Starts as the other ends.
        self.event(4, (18, 20))
        cancelled = self.event(3, (18, 20))
        Event.objects.filter(pk=cancelled).update(cancelled=True)

        found = self.clashes(at(3, 19), at(3, 20), venue=self.lh1.pk)
        self.assertEqual([(c['id'], c['same_venue']) for c in found['clashes']], [(same, True), (elsewhere, False)])
        self.assertEqual(len(found['that_day']), 3)
        self.assertEqual(found['periods'], [])
        self.assertEqual(self.clashes(at(3, 19), at(3, 20), exclude=same)['clashes'][0]['id'], elsewhere)
        self.assertEqual(self.clashes(at(5, 9), at(5, 10))['clashes'], [])

    def test_exams_and_holidays(self):
        Period.objects.create(name='Mid-sem exams', kind=Period.EXAMS, first_day=TODAY + timedelta(10),
                              last_day=TODAY + timedelta(15))
        self.assertEqual(self.clashes(at(9), at(9, 20))['periods'], [])
        self.assertEqual(self.clashes(at(12), at(12, 20))['periods'][0]['name'], 'Mid-sem exams')
        # A weekly series that runs into them.
        found = self.clashes(at(1), at(1, 20), repeat='weekly', until=str(TODAY + timedelta(30)))
        self.assertEqual(len(found['periods']), 1)

    def test_every_time_in_a_series(self):
        later = self.event(17)
        found = self.clashes(at(3), at(3, 20), repeat='weekly', until=str(TODAY + timedelta(30)))
        self.assertEqual([c['id'] for c in found['clashes']], [later])

    def test_nonsense(self):
        self.assertEqual(self.request('get', f'clashes/?start={at(3)}').status_code, 400)


def unfold(text):
    """The lines of a calendar, as an app reads them."""
    return text.replace('\r\n ', '').split('\r\n')


class CalendarTests(ClubsTestCase):
    def test_escaping_and_folding(self):
        self.assertEqual(escape('a, b; c\\d\nnext'), 'a\\, b\\; c\\\\d\\nnext')
        for line in ('x' * 200, 'DESCRIPTION:' + 'नमस्ते ' * 30, 'short'):
            folded = fold(line)
            self.assertTrue(all(len(part.encode()) <= 75 for part in folded.split('\r\n')))
            self.assertEqual(folded.replace('\r\n ', ''), line)

    def test_a_clubs_calendar(self):
        pk = self.event(title='Rust, again; and more', description='Line one\nLine two')
        cancelled = self.event(5)
        self.edit(cancelled, cancelled=True)
        hidden = self.event(6)
        Event.objects.filter(pk=hidden).update(hidden=True)
        Event.objects.create(club=self.club, title='Long ago', category='Talk', place='LH1',
                             start=timezone.now() - timedelta(days=60), end=timezone.now() - timedelta(days=60) + timedelta(hours=1))

        response = self.client.get(f'{self.path}clubs/{self.club.pk}/calendar.ics')
        self.assertEqual(response['Content-Type'], 'text/calendar; charset=utf-8')
        lines = unfold(response.content.decode())
        self.assertEqual((lines[0], lines[-2], lines[-1]), ('BEGIN:VCALENDAR', 'END:VCALENDAR', ''))
        self.assertIn('X-WR-CALNAME:Coding Club', lines)
        self.assertEqual(lines.count('BEGIN:VEVENT'), 2)
        self.assertIn('SUMMARY:Rust\\, again\\; and more', lines)
        self.assertIn(f'UID:event-{pk}@niser-app', lines)
        self.assertIn('LOCATION:LH1', lines)
        self.assertIn(f'URL:http://testserver/events/{pk}', lines)
        self.assertTrue(any(line.startswith('DESCRIPTION:Line one\\nLine two') for line in lines))
        self.assertEqual(lines.count('STATUS:CANCELLED'), 1)
        self.assertIn('SEQUENCE:1', lines)
        start = Event.objects.get(pk=pk).start.astimezone(dt_timezone.utc)
        self.assertIn(f'DTSTART:{start:%Y%m%dT%H%M%SZ}', lines)

    def test_one_event(self):
        pk = self.event()
        response = self.client.get(f'{self.path}{pk}/calendar.ics')
        self.assertEqual(unfold(response.content.decode()).count('BEGIN:VEVENT'), 1)
        self.assertIn('attachment; filename="intro-to-rust.ics"', response['Content-Disposition'])

    def test_not_hidden_ones(self):
        pk = self.event()
        Club.objects.update(hidden=True)
        self.assertEqual(self.client.get(f'{self.path}clubs/{self.club.pk}/calendar.ics').status_code, 404)
        self.assertEqual(self.client.get(f'{self.path}{pk}/calendar.ics').status_code, 404)
