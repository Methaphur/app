from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from unittest import skipUnless
from unittest.mock import patch

from django.core.cache import cache
from django.db import connection, connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from knox.models import get_token_model

from app.models import User
from app.post_tests import PostHelpers

from .models import Auction, Bid, Condition, Listing, ListingType, Location


class AuctionTests(PostHelpers, TestCase):
    path = '/api/listings/'
    model = Listing
    details = {
        'title': 'Hercules bicycle', 'category': 'Bicycles', 'price': 1000, 'condition': 'Good',
        'location': 'Krishna Hostel (DoH 1)', 'description': 'New tyres, old bell',
        'minutes': 60, 'increment': 50, 'buyout': 3000,
    }

    def setUp(self):
        super().setUp()
        self.third = User.objects.create_user('third@niser.ac.in', name='Tara Third')

    # --- Helpers ---

    def bid(self, pk, amount, user):
        return self.request('post', f'{pk}/bids/', {'amount': amount}, user)

    def bids(self, pk, user=None):
        return self.request('get', f'{pk}/bids/', user=user).json()

    def get(self, pk, user=None):
        return self.request('get', f'{pk}/', user=user).json()

    def close(self, pk, sell=True, user='owner'):
        return self.request('post', f'{pk}/close/', {'sell': sell}, self.owner if user == 'owner' else user)

    def reopen(self, pk, bids='keep', minutes=60, user='owner'):
        return self.request('post', f'{pk}/reopen/', {'bids': bids, 'minutes': minutes}, self.owner if user == 'owner' else user)

    def pass_time(self, **kwargs):
        """As if this much time had passed."""
        for auction in Auction.objects.all():
            auction.ends -= timedelta(**kwargs)
            auction.closed = auction.closed and auction.closed - timedelta(**kwargs)
            auction.save()

    # --- Starting one ---

    def test_starting_one(self):
        before = timezone.now()
        pk = self.make()
        auction = self.get(pk)['auction']
        ends = Auction.objects.get().ends
        self.assertTrue(before + timedelta(minutes=60) <= ends <= timezone.now() + timedelta(minutes=60))
        del auction['ends']
        self.assertEqual(auction, {
            'increment': 50, 'buyout': 3000, 'closed': None, 'bids': 0, 'highest': None, 'next': 1000, 'winning': False,
        })

    def test_ordinary_listings_are_not_auctions(self):
        pk = self.make(minutes=None, increment=None, buyout=None)
        self.assertIsNone(self.get(pk)['auction'])
        self.assertEqual(self.bid(pk, 5000, self.other).status_code, 404)
        self.assertEqual(self.request('get', f'{pk}/bids/').status_code, 404)
        self.assertEqual(self.close(pk).status_code, 404)
        self.assertEqual(self.reopen(pk).status_code, 404)

    def test_buyout_is_optional(self):
        for blank in (None, ''):
            self.assertIsNone(self.get(self.make(buyout=blank))['auction']['buyout'])

    def test_mistakes(self):
        for name, value in (('minutes', 9), ('minutes', 30 * 24 * 60 + 1), ('minutes', 'x'), ('increment', 0), ('increment', None),
                            ('buyout', 1000), ('buyout', 'x'), ('increment', 10 ** 8)):
            with self.subTest(name, value=value):
                response = self.post(**{name: value})
                self.assertEqual(response.status_code, 400)
                self.assertIn(name, response.json())
        self.assertFalse(Listing.objects.exists())

    # --- Bidding ---

    def test_bids_must_be_high_enough(self):
        pk = self.make()
        self.assertEqual(self.bid(pk, 999, self.other).json(), {'amount': 'Bid at least ₹1000.'})
        self.assertEqual(self.bid(pk, 1000, self.other).status_code, 204)
        self.assertEqual(self.get(pk)['auction']['next'], 1050)
        self.assertEqual(self.bid(pk, 1049, self.third).json(), {'amount': 'Bid at least ₹1050.'})
        self.assertEqual(self.bid(pk, 1050, self.third).status_code, 204)
        self.assertEqual(self.bid(pk, 2990, self.other).status_code, 204)
        # A whole raise would be more than it takes to buy it outright.
        self.assertEqual(self.get(pk)['auction']['next'], 3000)

    def test_bids_that_are_refused(self):
        pk = self.make()
        for amount in (-1, 'lots', 10 ** 12, None, ''):
            self.assertIn('amount', self.bid(pk, amount, self.other).json())
        self.assertEqual(self.bid(pk, 1000, None).status_code, 401)
        self.assertEqual(self.bid(pk, 1000, self.owner).status_code, 400)
        Listing.objects.update(hidden=True)
        self.assertEqual(self.bid(pk, 1000, self.other).status_code, 404)
        self.assertEqual(self.request('get', f'{pk}/bids/', user=self.other).status_code, 404)
        self.assertFalse(Bid.objects.exists())

    def test_nobody_outbids_themselves(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.assertEqual(self.bid(pk, 2000, self.other).status_code, 400)
        self.assertEqual(self.bid(pk, 3000, self.other).status_code, 204)

    def test_no_offers_in_an_auction(self):
        pk = self.make()
        self.assertEqual(self.request('put', f'{pk}/offer/', {'amount': 5}, self.other).status_code, 404)

    def test_everyone_sees_amounts_but_only_the_seller_sees_names(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.bid(pk, 1100, self.third)
        for user in (None, self.other):
            response = self.request('get', f'{pk}/bids/', user=user)
            self.assertEqual([each['amount'] for each in response.json()], [1100, 1000])
            for page in (response, self.request('get', f'{pk}/', user=user), self.request('get', user=user)):
                for name in (b'Tara', b'third@', b'Oscar', b'other@'):
                    self.assertNotIn(name, page.content)
        self.assertEqual([each['mine'] for each in self.bids(pk, self.other)], [False, True])
        self.assertEqual(self.bids(pk, self.owner)[0]['by'], {'name': 'Tara Third', 'email': 'third@niser.ac.in'})

    def test_winning(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.bid(pk, 1100, self.third)
        auction = self.get(pk, self.third)['auction']
        self.assertEqual((auction['bids'], auction['highest'], auction['winning']), (2, 1100, True))
        self.assertFalse(self.get(pk, self.other)['auction']['winning'])
        self.assertFalse(self.get(pk)['auction']['winning'])

    # --- The end ---

    def test_buying_out(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.assertEqual(self.bid(pk, 5000, self.third).status_code, 204)
        post = self.get(pk, self.third)
        self.assertEqual((post['sold'], post['sale']['price'], post['sale']['yours']), (True, 3000, True))
        self.assertTrue(post['auction']['closed'])
        self.assertEqual(self.bid(pk, 5000, self.other).status_code, 400)

    def test_time_runs_out(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.bid(pk, 1100, self.third)
        self.pass_time(minutes=61)
        self.assertEqual(self.bid(pk, 1200, self.other).status_code, 400)
        post = self.get(pk, self.owner)
        self.assertEqual((post['sold'], post['sale']['buyer']['name'], post['sale']['price']), (True, 'Tara Third', 1100))
        # Not when somebody looked.
        self.assertEqual(post['auction']['closed'], post['auction']['ends'])

    def test_time_runs_out_without_bids(self):
        pk = self.make()
        self.pass_time(minutes=61)
        post = self.get(pk)
        self.assertFalse(post['sold'])
        self.assertTrue(post['auction']['closed'])

    def test_a_late_bid_is_refused_even_if_nothing_has_closed_it(self):
        pk = self.make()
        self.pass_time(minutes=61)
        with patch('listings.auctions.settle'):
            self.assertEqual(self.bid(pk, 3000, self.other).status_code, 400)

    def test_closing_it_early(self):
        for sell in (True, False):
            pk = self.make()
            self.bid(pk, 1000, self.other)
            self.assertEqual(self.close(pk, sell, self.other).status_code, 403)
            self.assertEqual(self.close(pk, sell, None).status_code, 401)
            self.assertEqual(self.close(pk, None).status_code, 400)
            self.assertEqual(self.close(pk, sell).status_code, 204)
            post = self.get(pk, self.owner)
            self.assertEqual((post['sold'], bool(post['sale'])), (sell, sell))
            self.assertTrue(post['auction']['closed'])
            self.assertEqual(self.close(pk, sell).status_code, 400)

    def test_listed_for_two_days_after_it_closes(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.pass_time(minutes=61)
        self.assertEqual(self.listed(), [pk])
        self.pass_time(hours=46)
        self.assertEqual(self.listed(), [pk])
        self.pass_time(hours=2)
        self.assertEqual(self.listed(), [])
        self.assertEqual(self.listed('mine=1', self.owner), [pk])

    def test_listing_only_auctions(self):
        pk = self.make()
        sale = self.make(minutes=None)
        self.assertEqual(self.listed(), [sale, pk])
        self.assertEqual(self.listed('auction=1'), [pk])

    # --- Opening it again ---

    def test_reopening(self):
        for bids, left, following in (('keep', [1100, 1050, 1000], 1150), ('drop_highest', [1050], 1100), ('clear', [], 1000)):
            with self.subTest(bids):
                pk = self.make()
                self.bid(pk, 1000, self.third)
                self.bid(pk, 1050, self.other)
                self.bid(pk, 1100, self.third)
                self.close(pk)
                self.assertEqual(self.reopen(pk, bids).status_code, 204)
                post = self.get(pk, self.owner)
                self.assertEqual((post['sold'], post['sale'], post['auction']['closed']), (False, None, None))
                self.assertEqual([each['amount'] for each in self.bids(pk)], left)
                self.assertEqual(post['auction']['next'], following)
                self.assertEqual(self.bid(pk, following, self.other if bids == 'keep' else self.third).status_code, 204)

    def test_reopening_after_a_long_time(self):
        pk = self.make()
        self.pass_time(days=10)
        self.assertEqual(self.listed(), [])
        self.assertEqual(self.reopen(pk).status_code, 204)
        self.assertEqual(self.listed(), [pk])

    def test_reopening_after_a_buyout(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.bid(pk, 3000, self.third)
        self.assertIn('bids', self.reopen(pk).json())
        self.assertTrue(self.get(pk)['sold'])
        self.assertEqual(self.reopen(pk, 'drop_highest').status_code, 204)
        self.assertEqual([each['amount'] for each in self.bids(pk)], [1000])

    def test_reopening_that_is_refused(self):
        pk = self.make()
        self.assertEqual(self.reopen(pk).status_code, 400)
        self.close(pk)
        self.assertEqual(self.reopen(pk, user=self.other).status_code, 403)
        self.assertEqual(self.reopen(pk, user=None).status_code, 401)
        self.assertIn('minutes', self.reopen(pk, minutes=1).json())
        self.assertIn('bids', self.reopen(pk, 'steal').json())
        self.assertTrue(Auction.objects.get().closed)

    # --- Editing ---

    def edit(self, pk, **changes):
        return self.request('patch', f'{pk}/', changes, self.owner)

    def test_prices_can_change_until_someone_bids(self):
        pk = self.make()
        self.assertEqual(self.edit(pk, price=500, increment=10, buyout='').status_code, 200)
        post = self.get(pk)
        self.assertEqual((post['price'], post['auction']['increment'], post['auction']['buyout']), (500, 10, None))
        self.assertIn('buyout', self.edit(pk, buyout=500).json())
        self.bid(pk, 500, self.other)
        for change in ({'price': 400}, {'increment': 20}, {'buyout': 900}):
            self.assertEqual(self.edit(pk, **change).status_code, 400)
        # Sending the same ones is fine, since a form sends everything.
        self.assertEqual(self.edit(pk, price=500, increment=10, buyout='', title='New name').status_code, 200)
        self.assertEqual(self.get(pk)['title'], 'New name')

    def test_the_time_cannot_be_edited(self):
        pk = self.make()
        ends = Auction.objects.get().ends
        self.edit(pk, minutes=9999)
        self.assertEqual(Auction.objects.get().ends, ends)

    def test_it_cannot_be_marked_as_sold(self):
        pk = self.make()
        self.assertEqual(self.edit(pk, sold=True).status_code, 400)
        self.assertFalse(Listing.objects.get().sold)

    def test_a_sale_cannot_become_an_auction(self):
        pk = self.make(minutes=None)
        self.assertEqual(self.edit(pk, minutes=60, increment=5, buyout=90000).status_code, 200)
        self.assertFalse(Auction.objects.exists())

    def test_deleting_it(self):
        pk = self.make()
        self.bid(pk, 1000, self.other)
        self.assertEqual(self.request('delete', f'{pk}/', user=self.owner).status_code, 204)
        self.assertFalse(Bid.objects.exists())

    def test_the_list_does_not_query_per_auction(self):
        for _ in range(3):
            self.bid(self.make(), 1000, self.other)
        with self.assertNumQueries(3):
            self.request('get')


@skipUnless(connection.vendor == 'postgresql', 'SQLite locks everything')
class SimultaneousTests(TransactionTestCase):
    def test_only_one_of_many_simultaneous_bids_is_accepted(self):
        cache.clear()
        owner = User.objects.create_user('owner@niser.ac.in', name='Olive Owner')
        # The seeded choices are gone by the time this runs.
        listing = Listing.objects.create(
            op=owner.profile, title='Lamp', price=100, description='x', photo='x.jpg',
            category=ListingType.objects.get_or_create(name='Books')[0],
            condition=Condition.objects.get_or_create(condition='Good')[0],
            location=Location.objects.get_or_create(location='Elsewhere')[0],
        )
        Auction.objects.create(listing=listing, increment=10, ends=timezone.now() + timedelta(hours=1))
        tokens = []
        for n in range(8):
            user = User.objects.create_user(f'user{n}@niser.ac.in', name=f'User {n}')
            tokens.append(get_token_model().objects.create(user)[1])

        def bid(token):
            try:
                return self.client_class().post(
                    f'/api/listings/{listing.pk}/bids/', {'amount': 100},
                    content_type='application/json', headers={'authorization': f'Token {token}'},
                ).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(8) as pool:
            statuses = list(pool.map(bid, tokens))
        self.assertEqual(sorted(statuses), [204] + [400] * 7)
        self.assertEqual(Bid.objects.count(), 1)
