from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase
from django.utils import timezone

from notifications.models import Notification
from notifications.tests import NotificationTestCase

from .models import Club, Event, Venue
from .reminders import remind_at
from .tests import DETAILS, TODAY, at


def moment(days, hour, minute=0):
    return timezone.make_aware(datetime.combine(TODAY + timedelta(days=days), time(hour, minute)))


class RemindAtTests(SimpleTestCase):
    def test_two_hours_before_or_the_evening_before(self):
        now = moment(0, 9)
        self.assertEqual(remind_at(moment(3, 18), now), moment(3, 16))
        self.assertEqual(remind_at(moment(3, 10), now), moment(3, 8))
        self.assertEqual(remind_at(moment(3, 8), now), moment(2, 20))
        self.assertEqual(remind_at(moment(0, 10, 30), now), None)
        self.assertEqual(remind_at(moment(1, 7), now), moment(0, 20))


class EventNotificationTests(NotificationTestCase):
    def setUp(self):
        super().setUp()
        self.club = Club.objects.create(name='Coding Club')
        self.club.managers.add(self.owner)
        self.lh1 = Venue.objects.create(name='LH1')

    def event(self, days=3, hours=(18, 20), **changes):
        data = {**DETAILS, 'club': self.club.pk, 'venue': self.lh1.pk, 'start': at(days, hours[0]), 'end': at(days, hours[1]),
                **changes}
        return self.ok('post', 'events/', data, self.owner)['id']

    def subscribe(self, user):
        self.ok('put', f'events/clubs/{self.club.pk}/subscribed/', {'on': True}, user)

    def interested(self, pk, user):
        self.ok('put', f'events/{pk}/interested/', {'on': True}, user)

    def edit(self, pk, query='', **changes):
        self.ok('patch', f'events/{pk}/{query}', changes, self.owner)

    def told_at(self, days, hour, user):
        """What someone was told, once anyone's phone or browser asked at that time."""
        with patch('django.utils.timezone.now', return_value=moment(days, hour)):
            self.ok('get', 'notifications/unread/', user=self.third)
        return [title for _, title in self.told(user)]

    def test_subscribers_hear_of_new_events(self):
        self.subscribe(self.other)
        self.subscribe(self.owner)
        pk = self.event()
        self.assertEqual(self.told(self.other), [('club_event', 'Coding Club: Intro to Rust')])
        self.assertEqual(self.told(self.owner), [])
        self.assertEqual(self.told(self.third), [])
        self.event()
        self.assertEqual(Notification.objects.get(user=self.other).path, f'/events/{Event.objects.last().pk}')
        self.assertNotEqual(Event.objects.last().pk, pk)

    def test_once_for_a_series(self):
        self.subscribe(self.other)
        self.event(repeat='weekly', until=str(TODAY + timedelta(days=30)))
        self.assertEqual(Event.objects.count(), 4)
        notification = Notification.objects.get(user=self.other)
        self.assertIn('Weekly until', notification.body)

    def test_everyone_who_asks_hears_of_every_event_once(self):
        self.prefer(self.third, {'new_event': 'phone'})
        self.prefer(self.other, {'new_event': 'phone'})
        self.subscribe(self.other)
        self.event()
        self.assertEqual(self.told(self.third), [('new_event', 'Coding Club: Intro to Rust')])
        self.assertEqual(self.told(self.other), [('club_event', 'Coding Club: Intro to Rust')])

    def test_off_if_they_say_so(self):
        self.subscribe(self.other)
        self.prefer(self.other, {'club_event': 'off'})
        self.event()
        self.assertEqual(self.told(self.other), [])

    def test_changes_that_matter(self):
        pk = self.event()
        self.subscribe(self.other)
        self.interested(pk, self.third)
        self.edit(pk, description='Bring two laptops.')
        self.assertEqual(self.told(self.other) + self.told(self.third), [])
        self.edit(pk, start=at(4), end=at(4, 20))
        self.assertEqual(self.told(self.other), [('event_changed', 'Changed: Intro to Rust')])
        self.assertEqual(self.told(self.third), [('event_changed', 'Changed: Intro to Rust')])
        self.assertEqual(self.told(self.owner), [])
        self.edit(pk, cancelled=True)
        self.assertEqual(self.told(self.third), [('event_changed', 'Cancelled: Intro to Rust')])
        self.edit(pk, cancelled=False)
        self.assertEqual(self.told(self.third), [('event_changed', 'Back on: Intro to Rust')])

    def test_the_rest_of_a_series(self):
        self.event(repeat='weekly', until=str(TODAY + timedelta(days=30)))
        first, second, third, *_ = Event.objects.order_by('start')
        self.interested(third.pk, self.third)
        self.edit(second.pk, '?scope=upcoming', cancelled=True)
        self.assertIn('rest of the series', Notification.objects.get(user=self.third).body)
        self.assertEqual(self.told(self.third), [('event_changed', 'Cancelled: Intro to Rust')])
        self.assertTrue(Event.objects.get(pk=third.pk).cancelled)
        self.assertFalse(Event.objects.get(pk=first.pk).cancelled)

    def test_reminders(self):
        pk = self.event(3, (18, 20))
        self.interested(pk, self.other)
        self.assertEqual(self.told_at(3, 15, self.other), [])
        self.assertEqual(self.told_at(3, 16, self.other), ['Today, 6:00 pm: Intro to Rust'])
        self.assertEqual(self.told_at(3, 17, self.other), [])

    def test_early_ones_the_evening_before(self):
        pk = self.event(3, (8, 10))
        self.interested(pk, self.other)
        self.assertEqual(self.told_at(2, 20, self.other), ['Tomorrow, 8:00 am: Intro to Rust'])

    def test_again_when_moved_but_not_when_cancelled(self):
        pk = self.event(3, (18, 20))
        self.interested(pk, self.other)
        self.assertEqual(len(self.told_at(3, 16, self.other)), 1)
        self.edit(pk, start=at(5), end=at(5, 20))
        self.told(self.other)
        self.assertEqual(self.told_at(5, 16, self.other), ['Today, 6:00 pm: Intro to Rust'])
        other = self.event(6, (18, 20))
        self.interested(other, self.other)
        self.edit(other, cancelled=True)
        self.told(self.other)
        self.assertEqual(self.told_at(6, 16, self.other), [])

    def test_hidden_events_tell_nobody(self):
        self.subscribe(self.other)
        pk = self.event()
        Event.objects.filter(pk=pk).update(hidden=True)
        self.assertEqual(self.ok('get', 'notifications/', user=self.other)['results'], [])
