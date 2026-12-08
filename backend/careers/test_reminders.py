from datetime import date, datetime, time, timedelta
from unittest.mock import patch

from django.test import SimpleTestCase
from django.utils import timezone
from knox.models import get_token_model

from app.models import User
from notifications.models import Notification, Preferences
from notifications.tests import NotificationTestCase

from . import reminders
from .models import CATEGORIES, Opportunity
from .reminders import next_reminder
from .tests import DETAILS

# Kept, in case midnight passes while testing.
TODAY = timezone.localdate()


def day(days):
    return TODAY + timedelta(days=days)


class NextReminderTests(SimpleTestCase):
    def test_next_reminder(self):
        deadline = date(2027, 1, 20)
        for today, expected in (
            (date(2026, 12, 1), date(2027, 1, 13)), (date(2027, 1, 12), date(2027, 1, 13)),
            (date(2027, 1, 13), date(2027, 1, 19)), (date(2027, 1, 18), date(2027, 1, 19)),
            (date(2027, 1, 19), None), (date(2027, 1, 20), None), (date(2027, 2, 1), None),
        ):
            with self.subTest(today=today):
                self.assertEqual(next_reminder(deadline, today), expected)
        self.assertIsNone(next_reminder(None, date(2027, 1, 1)))


# Don't go more than 30 days ahead, when notifications are deleted.
class CareersTestCase(NotificationTestCase):
    def post(self, days=30, **changes):
        deadline = '' if days is None else str(day(days))
        return self.make('careers', {**DETAILS, 'deadline': deadline}, **changes)

    def save(self, pk, user=None):
        self.ok('put', f'careers/{pk}/saved/', {'on': True}, user or self.other)

    def saved(self, days=30, **changes):
        """A new post that someone has saved."""
        pk = self.post(days, **changes)
        self.save(pk)
        return pk

    def edit(self, pk, **changes):
        self.ok('patch', f'careers/{pk}/', changes, self.owner)

    def at(self, days, hour=12):
        now = timezone.make_aware(datetime.combine(day(days), time(hour)))
        return patch('django.utils.timezone.now', return_value=now)

    def told_on(self, days, hour=12, user=None):
        """What someone was told, once anyone's phone or browser asked."""
        with self.at(days, hour):
            self.ok('get', 'notifications/unread/', user=self.third)
        return [title for _, title in self.told(user or self.other)]


class ReminderTests(CareersTestCase):
    def test_a_week_and_a_day_before(self):
        self.saved()
        for days, expected in (
            (0, []), (22, []), (23, ['In 7 days: Summer research programme']), (24, []),
            (28, []), (29, ['Tomorrow: Summer research programme']), (30, []), (31, []),
        ):
            for _ in range(2):
                with self.subTest(days=days):
                    self.assertEqual(self.told_on(days), expected)
                expected = []

    def test_what_it_says(self):
        pk = self.saved()
        self.told_on(0)
        with self.at(29):
            reminders.send_due()
        reminder = Notification.objects.get(user=self.other)
        deadline = day(30)
        self.assertEqual(reminder.body, f'Institute of Mathematics. Deadline: {deadline.day} {deadline:%b %Y}.')
        self.assertEqual((reminder.kind, reminder.alert, reminder.path), ('deadline', True, f'/careers/{pk}'))

    def test_late_if_nobody_asked(self):
        self.saved()
        self.assertEqual(self.told_on(26), ['In 4 days: Summer research programme'])
        self.assertEqual(self.told_on(30), ['Today: Summer research programme'])
        self.assertEqual(self.told_on(30), [])

    def test_not_once_it_has_passed(self):
        self.saved()
        self.assertEqual(self.told_on(31), [])
        self.assertIsNone(Opportunity.objects.get().remind_on)

    def test_not_in_the_night(self):
        self.saved()
        for hour in (0, 8):
            self.assertEqual(self.told_on(23, hour), [])
        self.assertEqual(len(self.told_on(23, 9)), 1)

    def test_not_as_soon_as_it_is_posted(self):
        self.saved(days=5)
        self.assertEqual(self.told_on(0), [])
        self.assertEqual(self.told_on(4), ['Tomorrow: Summer research programme'])

    def test_only_people_who_saved_it(self):
        pk = self.saved()
        self.save(pk, self.owner)
        self.save(pk, self.third)
        self.ok('put', f'careers/{pk}/saved/', {'on': False}, self.third)
        with self.at(23):
            reminders.send_due()
        self.assertEqual(set(Notification.objects.values_list('user', flat=True)), {self.owner.pk, self.other.pk})

    def test_not_if_turned_off(self):
        self.saved()
        self.prefer(self.other, {'deadline': 'off'})
        self.assertEqual(self.told_on(23), [])

    def test_not_if_closed_or_hidden(self):
        pk = self.saved()
        for field in ('closed', 'hidden'):
            Opportunity.objects.update(closed=False, hidden=False)
            Opportunity.objects.filter(pk=pk).update(**{field: True})
            self.assertEqual(self.told_on(23), [])
        Opportunity.objects.update(closed=False, hidden=False)
        self.assertEqual(len(self.told_on(23)), 1)

    def test_only_one_of_two_requests_sends_it(self):
        self.saved()
        with self.at(23):
            looked = list(Opportunity.objects.all())
            reminders.send_due()
            # As if this one had looked before the other finished.
            with patch('careers.reminders.Opportunity.objects.filter', side_effect=self.stale(looked)):
                reminders.send_due()
        self.assertEqual(len(self.told(self.other)), 1)

    def stale(self, looked):
        """Stands in for filter(): the first look is out of date, and the rest are real."""
        real, looks = Opportunity.objects.filter, iter([looked])
        return lambda **kwargs: next(looks, None) or real(**kwargs)

    def test_phones_are_told(self):
        _, token = get_token_model().objects.create(self.other)
        login = {'authorization': f'Token {token}'}
        device = self.client.post('/api/notifications/device/', headers=login).json()['token']
        pk = self.saved()
        with self.at(23), patch('notifications.views.SETTLE_TIME', timedelta(0)):
            response = self.client.get('/api/notifications/alerts/', headers={'authorization': f'Device {device}'})
        self.assertEqual([(each['channel'], each['path']) for each in response.json()], [('careers', f'/careers/{pk}')])


class ChangeTests(CareersTestCase):
    def test_moving_the_deadline(self):
        pk = self.saved()
        self.assertEqual(len(self.told_on(23)), 1)
        with self.at(24):
            self.edit(pk, deadline=str(day(36)))
        self.assertEqual(self.told(self.other), [('deadline', 'New date: Summer research programme')])
        self.assertEqual(self.told_on(28), [])
        self.assertEqual(self.told_on(29), ['In 7 days: Summer research programme'])

    def test_removing_and_adding_the_deadline(self):
        pk = self.saved()
        self.edit(pk, deadline=None)
        self.assertIn('no longer has a deadline', self.words(self.other))
        self.told(self.other)
        self.assertEqual(self.told_on(23), [])
        self.edit(pk, deadline=str(day(35)))
        self.assertEqual(len(self.told(self.other)), 1)
        self.assertEqual(len(self.told_on(28)), 1)

    def test_other_changes_tell_nobody(self):
        pk = self.saved()
        self.edit(pk, title='New title', deadline=str(day(30)))
        self.assertEqual(self.told(self.other), [])

    def test_closing_it(self):
        pk = self.saved()
        self.edit(pk, closed=True, deadline=str(day(40)))
        self.assertEqual(self.told(self.other), [('deadline', 'Closed: Summer research programme')])
        self.edit(pk, closed=True)
        self.edit(pk, deadline=str(day(35)))
        self.assertEqual(self.told(self.other), [])
        self.assertEqual(self.told_on(28), [])

    def test_whoever_changed_it_is_not_told(self):
        pk = self.saved()
        self.save(pk, self.owner)
        self.edit(pk, deadline=str(day(40)))
        self.edit(pk, closed=True)
        self.assertEqual(self.told(self.owner), [])

    def test_hidden_and_deleted_posts(self):
        pk = self.saved()
        self.edit(pk, deadline=str(day(40)))
        unread = lambda: self.ok('get', 'notifications/unread/', user=self.other)['count']
        self.assertEqual(unread(), 1)
        Opportunity.objects.update(hidden=True)
        self.assertEqual(unread(), 0)
        self.ok('delete', f'careers/{pk}/', user=self.owner)
        self.assertFalse(Notification.objects.exists())


class NewOpportunityTests(CareersTestCase):
    def test_off_unless_asked_for(self):
        self.prefer(self.other, {'new_opportunity': 'app'})
        self.post()
        self.assertEqual(self.told(self.other), [('new_opportunity', 'Internship: Summer research programme')])
        self.assertEqual(self.told(self.third), [])

    def test_not_whoever_posted_it(self):
        self.prefer(self.owner, {'new_opportunity': 'app'})
        self.post()
        self.assertEqual(self.told(self.owner), [])

    def test_which_ones(self):
        for preferences, expected in (
            ({}, 1), ({'opportunity_categories': ['PhD', 'Internship']}, 1), ({'opportunity_categories': ['PhD']}, 0),
            ({'opportunity_words': 'physics, mathematics'}, 1), ({'opportunity_words': 'chemistry'}, 0),
            ({'opportunity_words': 'internship'}, 1),
        ):
            with self.subTest(preferences):
                Preferences.objects.all().delete()
                self.prefer(self.other, {'new_opportunity': 'app'}, **preferences)
                self.post()
                self.assertEqual(len(self.told(self.other)), expected)

    def test_dates(self):
        self.prefer(self.other, {'new_opportunity': 'app'})
        for changes, expected in (
            ({}, 'Deadline: '), ({'category': CATEGORIES[-1]}, 'Date: '), ({'days': None}, 'Institute of Mathematics.'),
        ):
            with self.subTest(changes):
                self.post(**changes)
                body = Notification.objects.get().body
                self.assertIn(expected, body)
                self.assertEqual('days' in changes, body == 'Institute of Mathematics.')
                Notification.objects.all().delete()
