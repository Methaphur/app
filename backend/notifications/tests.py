from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from knox.models import get_token_model

from app.models import User
from app.post_tests import PostHelpers
from listings.models import Auction, Listing
from lnf.models import Item

from .events import has_any, rupees
from .models import DEFAULT_LEVELS, Device, Follow, Notification, Preferences

LISTING = {
    'title': 'Hercules bicycle', 'category': 'Bicycles', 'price': 1000, 'condition': 'Good',
    'location': 'Krishna Hostel (DoH 1)', 'description': 'New tyres',
}
AUCTION = {**LISTING, 'minutes': 240, 'increment': 50, 'buyout': 3000}
ITEM = {'kind': 'Found', 'category': 'Umbrella', 'location': 'Library', 'description': 'Black'}


class NotificationTestCase(PostHelpers, TestCase):
    path = '/api/'

    def setUp(self):
        super().setUp()
        self.third = User.objects.create_user('third@niser.ac.in', name='Tara Third')

    def ok(self, *args, **kwargs):
        response = self.request(*args, **kwargs)
        self.assertLess(response.status_code, 300, response.content)
        return response.json() if response.content else None

    def make(self, section, details, user=None, **changes):
        data = {**details, 'photo': self.photo(), **changes}
        return self.ok('post', f'{section}/', data, user or self.owner, files=True)['id']

    def prefer(self, user, levels=None, **changes):
        self.ok('patch', 'notifications/preferences/', {'levels': levels or {}, **changes}, user)

    def bid(self, pk, amount, user):
        self.ok('post', f'listings/{pk}/bids/', {'amount': amount}, user)

    def offer(self, pk, amount, user):
        self.ok('put', f'listings/{pk}/offer/', {'amount': amount}, user)

    def follow(self, pk, on, user):
        self.ok('put', f'notifications/listings/{pk}/', {'on': on}, user)

    def told(self, user):
        """The kinds and titles of what they've been told since last asked."""
        notifications = Notification.objects.filter(user=user).order_by('pk')
        result = [(each.kind, each.title) for each in notifications]
        notifications.delete()
        return result

    def words(self, user):
        return ' '.join(f'{each.title} {each.body}' for each in Notification.objects.filter(user=user))

    def pass_time(self, **kwargs):
        for auction in Auction.objects.all():
            auction.ends -= timedelta(**kwargs)
            auction.save()


class NewPostTests(NotificationTestCase):
    def test_off_unless_asked_for(self):
        self.make('listings', LISTING)
        self.make('lnf', ITEM)
        self.assertFalse(Notification.objects.exists())

    def test_everyone_who_asked_is_told_except_the_poster(self):
        for user in (self.owner, self.other):
            self.prefer(user, {'new_listing': 'phone', 'new_lnf': 'app'})
        self.make('listings', LISTING)
        self.make('lnf', ITEM)
        self.assertEqual([(each.kind, each.alert) for each in Notification.objects.filter(user=self.other)], [
            ('new_lnf', False), ('new_listing', True),
        ])
        self.assertEqual(self.told(self.other), [('new_listing', 'New: Hercules bicycle'), ('new_lnf', 'Found: Umbrella')])
        self.assertEqual(self.told(self.owner), [])
        self.assertEqual(self.told(self.third), [])

    def test_which_listings(self):
        for preferences, sale, auction in (
            ({}, 1, 1),
            ({'listing_categories': ['Bicycles', 'Books']}, 1, 1),
            ({'listing_categories': ['Books']}, 0, 0),
            ({'listing_selling': 'sale'}, 1, 0),
            ({'listing_selling': 'auction'}, 0, 1),
            ({'listing_max_price': 1000}, 1, 1),
            ({'listing_max_price': 999}, 0, 0),
            ({'listing_words': 'guitar, HERCULES,'}, 1, 1),
            ({'listing_words': 'guitar'}, 0, 0),
            ({'listing_words': 'bicycle', 'listing_max_price': 5}, 0, 0),
        ):
            with self.subTest(preferences):
                Preferences.objects.all().delete()
                self.prefer(self.other, {'new_listing': 'app'}, **preferences)
                self.make('listings', LISTING)
                self.assertEqual(len(self.told(self.other)), sale)
                self.make('listings', AUCTION)
                self.assertEqual(len(self.told(self.other)), auction)

    def test_which_items(self):
        for preferences, expected in (
            ({}, 1), ({'lnf_kind': 'Found'}, 1), ({'lnf_kind': 'Lost'}, 0),
            ({'lnf_words': 'library'}, 1), ({'lnf_words': 'keys, wallet'}, 0),
        ):
            with self.subTest(preferences):
                Preferences.objects.all().delete()
                self.prefer(self.other, {'new_lnf': 'app'}, **preferences)
                self.make('lnf', ITEM)
                self.assertEqual(len(self.told(self.other)), expected)

    def test_a_failed_post_tells_nobody(self):
        self.prefer(self.other, {'new_listing': 'app'})
        self.request('post', 'listings/', {**LISTING, 'price': 'x'}, self.owner, files=True)
        self.assertEqual(self.told(self.other), [])

    def test_inactive_people_are_not_told(self):
        self.prefer(self.other, {'new_lnf': 'app'})
        User.objects.filter(pk=self.other.pk).update(is_active=False)
        self.make('lnf', ITEM)
        self.assertFalse(Notification.objects.exists())

    def test_old_ones_are_deleted(self):
        self.prefer(self.other, {'new_lnf': 'app'})
        self.make('lnf', ITEM)
        Notification.objects.update(created=timezone.now() - timedelta(days=31))
        self.make('lnf', ITEM)
        self.assertEqual(Notification.objects.count(), 1)

    def test_telling_many_people_takes_no_more_queries(self):
        def count():
            with CaptureQueriesContext(connection) as queries:
                self.make('listings', LISTING)
            return len(queries)
        users = [self.other, self.third, User.objects.create_user('fourth@niser.ac.in', name='Fay')]
        counts = []
        for user in users:
            self.prefer(user, {'new_listing': 'app'}, listing_categories=['Bicycles'])
            counts.append(count())
        self.assertEqual(len(set(counts)), 1, counts)
        self.assertEqual(Notification.objects.count(), 6)


class OfferTests(NotificationTestCase):
    def test_offers(self):
        pk = self.make('listings', LISTING)
        self.offer(pk, 900, self.other)
        self.assertEqual(self.told(self.owner), [('offer', '₹900 for Hercules bicycle')])
        # Nothing has changed.
        self.offer(pk, 900, self.other)
        self.assertEqual(self.told(self.owner), [])
        self.offer(pk, 950, self.other)
        self.assertEqual(self.told(self.owner), [('offer', '₹950 for Hercules bicycle')])
        # Other people's offers are private.
        self.offer(pk, 960, self.third)
        self.assertEqual(self.told(self.other), [])

    def test_accepting_one(self):
        pk = self.make('listings', LISTING)
        self.offer(pk, 900, self.other)
        self.offer(pk, 800, self.third)
        offer = Listing.objects.get().offers.get(amount=900)
        self.ok('post', f'listings/{pk}/offers/{offer.pk}/accept/', {'amount': 900}, self.owner)
        self.assertNotIn('900', self.words(self.third))
        self.assertNotIn('Oscar', self.words(self.third))
        self.assertEqual(self.told(self.other), [('offer_news', "It's yours: Hercules bicycle")])
        self.assertEqual(self.told(self.third), [('offer_news', 'Sold: Hercules bicycle')])

    def test_selling_it_elsewhere(self):
        pk = self.make('listings', LISTING)
        self.offer(pk, 900, self.other)
        self.follow(pk, True, self.third)
        for _ in range(2):
            self.ok('patch', f'listings/{pk}/', {'sold': True}, self.owner)
        for user in (self.other, self.third):
            self.assertEqual(self.told(user), [('offer_news', 'Sold: Hercules bicycle')])


class AuctionTests(NotificationTestCase):
    def test_bids(self):
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.assertIn('Oscar Other', self.words(self.owner))
        self.assertEqual(self.told(self.owner), [('bid', '₹1,000 bid for Hercules bicycle')])
        self.assertEqual(self.told(self.other), [])

        self.bid(pk, 1100, self.third)
        self.assertNotIn('Tara', self.words(self.other))
        self.assertEqual(self.told(self.other), [('rival_bid', "You've been outbid: Hercules bicycle")])
        self.assertEqual(self.told(self.third), [])

    def test_every_bid_or_only_when_outbid(self):
        fourth = User.objects.create_user('fourth@niser.ac.in', name='Fay')
        self.prefer(self.other, rival_bids='outbid')
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.bid(pk, 1100, self.third)
        self.assertEqual(len(self.told(self.other)), 1)
        self.bid(pk, 1200, fourth)
        self.assertEqual(self.told(self.other), [])
        self.assertEqual(len(self.told(self.third)), 1)
        self.prefer(self.other, rival_bids='every')
        self.bid(pk, 1300, self.third)
        self.assertEqual(self.told(self.other), [('rival_bid', 'New bid: Hercules bicycle')])

    def test_following_and_muting(self):
        pk = self.make('listings', AUCTION)
        path = f'notifications/listings/{pk}/'
        for user, on in ((self.owner, True), (self.other, False)):
            self.assertEqual(self.ok('get', path, user=user), {'on': on})
        self.prefer(self.third, rival_bids='outbid')
        self.follow(pk, True, self.third)
        self.assertEqual(self.ok('get', path, user=self.third), {'on': True})
        self.bid(pk, 1000, self.other)
        self.assertEqual(self.ok('get', path, user=self.other), {'on': True})
        self.assertEqual(len(self.told(self.third)), 1)

        self.follow(pk, False, self.other)
        self.follow(pk, False, self.owner)
        self.told(self.owner)
        self.bid(pk, 1100, self.third)
        self.assertEqual(self.told(self.other) + self.told(self.owner), [])
        self.assertEqual(Follow.objects.count(), 3)

    def test_following_something_hidden(self):
        pk = self.make('listings', AUCTION)
        Listing.objects.update(hidden=True)
        self.assertEqual(self.request('get', f'notifications/listings/{pk}/', user=self.other).status_code, 404)

    def test_turning_one_off(self):
        self.prefer(self.owner, {'bid': 'off'})
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.assertEqual(self.told(self.owner), [])

    def test_time_runs_out(self):
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.bid(pk, 1100, self.third)
        for user in (self.owner, self.other):
            self.told(user)
        self.pass_time(hours=5)
        for _ in range(2):
            self.ok('get', 'notifications/unread/', user=self.owner)
        self.assertIn('Sold to Tara Third for ₹1,100', self.words(self.owner))
        self.assertNotIn('Tara', self.words(self.other))
        self.assertEqual(self.told(self.owner), [('auction_over', 'Your auction is over: Hercules bicycle')])
        self.assertEqual(self.told(self.third), [('auction_news', 'You won: Hercules bicycle')])
        self.assertEqual(self.told(self.other), [('auction_news', 'Sold: Hercules bicycle')])

    def test_nobody_bid(self):
        self.make('listings', AUCTION)
        self.pass_time(hours=5)
        self.ok('get', 'notifications/', user=self.owner)
        self.assertIn('Nobody bid', self.words(self.owner))

    def test_closing_it_early_does_not_tell_the_seller(self):
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.told(self.owner)
        self.ok('post', f'listings/{pk}/close/', {'sell': False}, self.owner)
        self.assertEqual(self.told(self.owner), [])
        self.assertEqual(self.told(self.other), [('auction_news', 'Auction over: Hercules bicycle')])

    def test_buying_out(self):
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.told(self.owner)
        self.bid(pk, 3000, self.third)
        self.assertEqual(self.told(self.owner), [('auction_over', 'Your auction is over: Hercules bicycle')])
        self.assertEqual(self.told(self.other), [('auction_news', 'Sold: Hercules bicycle')])

    def test_reopening(self):
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.bid(pk, 1100, self.third)
        self.ok('post', f'listings/{pk}/close/', {'sell': True}, self.owner)
        for user in (self.other, self.third):
            self.told(user)
        self.ok('post', f'listings/{pk}/reopen/', {'bids': 'drop_highest', 'minutes': 60}, self.owner)
        self.assertIn('Your bids were removed', self.words(self.third))
        self.assertNotIn('removed', self.words(self.other))
        for user in (self.other, self.third):
            self.assertEqual(self.told(user), [('auction_news', 'Open again: Hercules bicycle')])

    def test_ending_soon(self):
        pk = self.make('listings', AUCTION)
        self.bid(pk, 1000, self.other)
        self.told(self.owner)
        self.pass_time(hours=2)
        self.ok('get', 'listings/')
        self.assertEqual(self.told(self.other), [])
        self.pass_time(minutes=61)
        for _ in range(2):
            self.ok('get', 'listings/')
        self.assertEqual(self.told(self.other), [('ending_soon', 'Ending soon: Hercules bicycle')])
        self.assertEqual(self.told(self.owner), [])
        self.assertIsNone(Auction.objects.get().closed)

    def test_short_auctions_give_no_warning(self):
        pk = self.make('listings', AUCTION, minutes=30)
        self.bid(pk, 1000, self.other)
        self.ok('get', 'listings/')
        self.assertEqual(self.told(self.other), [])


class ApiTests(NotificationTestCase):
    def setUp(self):
        super().setUp()
        self.prefer(self.other, {'new_lnf': 'phone', 'new_listing': 'phone'})

    def unread(self, user):
        return self.ok('get', 'notifications/unread/', user=user)['count']

    def test_needs_login(self):
        for path in ('', 'unread/', 'preferences/', 'alerts/', 'listings/1/'):
            self.assertEqual(self.request('get', f'notifications/{path}').status_code, 401)
        for path in ('read/', 'device/'):
            self.assertEqual(self.request('post', f'notifications/{path}').status_code, 401)

    def test_listing_and_reading_them(self):
        items = [self.make('lnf', ITEM) for _ in range(3)]
        page = self.ok('get', 'notifications/', user=self.other)['results']
        self.assertEqual([each['path'] for each in page], [f'/lnf/{pk}' for pk in reversed(items)])
        self.assertEqual(self.ok('get', 'notifications/', user=self.third)['results'], [])

        self.ok('post', 'notifications/read/', {'ids': [page[0]['id']]}, self.third)
        self.assertEqual(self.unread(self.other), 3)
        self.ok('post', 'notifications/read/', {'ids': [page[0]['id']]}, self.other)
        self.assertEqual(self.unread(self.other), 2)
        self.ok('post', 'notifications/read/', {}, self.other)
        self.assertEqual(self.unread(self.other), 0)

    def test_deleted_and_hidden_posts(self):
        self.make('listings', LISTING)
        pk = self.make('lnf', ITEM)
        self.assertEqual(self.unread(self.other), 2)
        Listing.objects.update(hidden=True)
        self.assertEqual(self.unread(self.other), 1)
        self.assertEqual(len(self.ok('get', 'notifications/', user=self.other)['results']), 1)
        self.ok('delete', f'lnf/{pk}/', user=self.owner)
        self.assertEqual(self.unread(self.other), 0)

    def test_preferences(self):
        self.assertEqual(self.ok('get', 'notifications/preferences/', user=self.third), {
            'levels': DEFAULT_LEVELS, 'listing_categories': [], 'listing_selling': 'any', 'listing_max_price': None,
            'listing_words': '', 'lnf_kind': 'any', 'lnf_words': '', 'opportunity_categories': [], 'opportunity_words': '',
            'rival_bids': 'every', 'quiet_from': None, 'quiet_to': None,
        })
        self.prefer(self.third, {'bid': 'off'}, listing_max_price=500)
        self.prefer(self.third, {'offer': 'app'}, quiet_from='23:00', quiet_to='07:00')
        preferences = self.ok('get', 'notifications/preferences/', user=self.third)
        self.assertEqual(preferences['levels'], {**DEFAULT_LEVELS, 'bid': 'off', 'offer': 'app'})
        self.assertEqual((preferences['listing_max_price'], preferences['quiet_from']), (500, '23:00:00'))
        self.prefer(self.third, listing_max_price='')
        self.assertIsNone(Preferences.objects.get(user=self.third).listing_max_price)

    def test_bad_preferences(self):
        for change in (
            {'levels': {'bid': 'loud'}}, {'levels': {'nonsense': 'app'}}, {'levels': ['bid']}, {'levels': {'bid': []}},
            {'listing_categories': ['Elephants']}, {'listing_selling': 'x'}, {'lnf_kind': 'x'}, {'rival_bids': 'x'},
            {'quiet_from': '23:00'}, {'quiet_from': 'late', 'quiet_to': '07:00'}, {'listing_words': 'x' * 501},
            {'opportunity_categories': ['Holiday']}, {'opportunity_categories': 'PhD'}, {'opportunity_categories': None},
            {'opportunity_words': 'x' * 501},
        ):
            with self.subTest(change):
                self.assertEqual(self.request('patch', 'notifications/preferences/', change, self.third).status_code, 400)

    # --- Phones ---

    def log_in(self, user):
        return get_token_model().objects.create(user)

    def register(self, token):
        response = self.client.post('/api/notifications/device/', headers={'authorization': f'Token {token}'})
        return response.json()['token']

    def ask(self, device, after=''):
        return self.client.get(f'/api/notifications/alerts/?after={after}', headers={'authorization': f'Device {device}'})

    def alerts(self, device, after=''):
        with patch('notifications.views.SETTLE_TIME', timedelta(0)):
            response = self.ask(device, after)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_alerts(self):
        self.make('lnf', ITEM)
        device = self.register(self.log_in(self.other)[1])
        # From before the phone was set up.
        self.assertEqual(self.alerts(device), [])
        item, listing = self.make('lnf', ITEM), self.make('listings', LISTING)
        alerts = self.alerts(device)
        self.assertEqual([(each['channel'], each['title'], each['path']) for each in alerts], [
            ('lnf', 'Found: Umbrella', f'/lnf/{item}'), ('listings', 'New: Hercules bicycle', f'/listings/{listing}'),
        ])
        self.assertEqual(self.alerts(device, alerts[0]['id']), alerts[1:])
        self.assertEqual(self.alerts(device, alerts[1]['id']), [])
        for nonsense in ('x', '-5'):
            self.assertEqual(self.alerts(device, nonsense), alerts)
        self.assertEqual(self.alerts(device, '9' * 30), [])
        self.assertEqual(self.ask(device).json(), [], 'Too soon')

    def test_no_alerts_for_what_was_read_or_hidden_or_only_for_the_app(self):
        device = self.register(self.log_in(self.other)[1])
        self.make('lnf', ITEM)
        self.assertEqual(len(self.alerts(device)), 1)
        Item.objects.update(hidden=True)
        self.assertEqual(self.alerts(device), [])
        Item.objects.update(hidden=False)
        self.ok('post', 'notifications/read/', {}, self.other)
        self.assertEqual(self.alerts(device), [])
        self.prefer(self.other, {'new_lnf': 'app'})
        self.make('lnf', ITEM)
        self.assertEqual(self.alerts(device), [])

    def test_alerts_wait_for_quiet_hours_to_end(self):
        device = self.register(self.log_in(self.other)[1])
        self.make('lnf', ITEM)
        with patch('notifications.views.Preferences.is_quiet', return_value=True):
            self.assertEqual(self.alerts(device), [])
        self.assertEqual(len(self.alerts(device)), 1)

    def test_only_the_latest_alerts(self):
        device = self.register(self.log_in(self.other)[1])
        for _ in range(3):
            self.make('lnf', ITEM)
        last = Notification.objects.first()
        with patch('notifications.views.MAX_ALERTS', 2):
            alerts = self.alerts(device)
        self.assertEqual((len(alerts), alerts[-1]['id']), (2, last.pk))

    def test_phones_hear_only_their_owners_alerts(self):
        device = self.register(self.log_in(self.third)[1])
        self.make('lnf', ITEM)
        self.assertEqual(self.alerts(device), [])

    def test_asking_for_alerts_closes_auctions(self):
        device = self.register(self.log_in(self.owner)[1])
        self.make('listings', AUCTION)
        self.pass_time(hours=5)
        self.assertEqual([each['channel'] for each in self.alerts(device)], ['selling'])

    def test_a_phones_token_is_good_for_nothing_else(self):
        device = self.register(self.log_in(self.other)[1])
        for word in ('Device', 'Token'):
            for path in ('auth/me/', 'notifications/', 'notifications/preferences/'):
                response = self.client.get(f'/api/{path}', headers={'authorization': f'{word} {device}'})
                self.assertEqual(response.status_code, 401)
        self.assertNotIn(device, str(Device.objects.values()))

    def test_a_login_cannot_ask_for_alerts(self):
        self.assertEqual(self.request('get', 'notifications/alerts/', user=self.other).status_code, 401)

    def test_phones_stop_working(self):
        login, token = self.log_in(self.other)
        first = self.register(token)
        # Setting it up again replaces it.
        device = self.register(token)
        self.assertEqual(self.ask(first).status_code, 401)
        # How a phone knows that it was us who said so.
        self.assertEqual(self.ask(first).headers['WWW-Authenticate'], 'Device')
        self.assertEqual(self.ask(device).status_code, 200)
        User.objects.update(is_active=False)
        self.assertEqual(self.ask(device).status_code, 401)
        User.objects.update(is_active=True)
        get_token_model().objects.filter(pk=login.pk).update(expiry=timezone.now() - timedelta(days=1))
        self.assertEqual(self.ask(device).status_code, 401)

    def test_logging_out_stops_the_phone(self):
        _, token = self.log_in(self.other)
        device = self.register(token)
        self.client.post('/api/auth/logout/', headers={'authorization': f'Token {token}'})
        self.assertEqual(self.ask(device).status_code, 401)

    def test_tokens_that_are_nonsense(self):
        for value in ('', 'x', 'x y', 'é'.encode('latin-1').decode('latin-1')):
            self.assertEqual(self.ask(value).status_code, 401)


class QuietTests(TestCase):
    def test_is_quiet(self):
        def quiet(start, end, hour, minute=0):
            now = timezone.make_aware(datetime(2026, 12, 8, hour, minute))
            return Preferences(quiet_from=start, quiet_to=end).is_quiet(now)

        self.assertFalse(quiet(None, None, 3))
        overnight = time(23), time(7)
        self.assertEqual([quiet(*overnight, *now) for now in ((22, 59), (23, 0), (3, 0), (6, 59), (7, 0), (12, 0))],
                         [False, True, True, True, False, False])
        afternoon = time(14), time(16)
        self.assertEqual([quiet(*afternoon, hour) for hour in (13, 14, 15, 16, 0)], [False, True, True, False, False])


class WordTests(TestCase):
    def test_has_any(self):
        self.assertTrue(has_any('', 'x'))
        self.assertTrue(has_any(' , ', 'x'))
        self.assertTrue(has_any('red bike, lamp', 'A Desk LAMP'))
        self.assertFalse(has_any('red bike', 'a red car', 'a bike'))

    def test_rupees(self):
        self.assertEqual([rupees(n) for n in (0, 999, 1000, 250000, 9999999)], ['₹0', '₹999', '₹1,000', '₹2,50,000', '₹99,99,999'])
