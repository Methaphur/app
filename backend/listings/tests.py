from unittest.mock import patch

from django.db.models import ProtectedError
from django.test import TestCase

from app.models import User
from app.post_tests import PostTests

from .models import Listing, ListingType, Offer


class ListingTests(PostTests, TestCase):
    path = '/api/listings/'
    model = Listing
    finished = 'sold'
    # One is to look for auctions that have ended.
    list_queries = 3
    details = {
        'title': 'Hercules bicycle', 'category': 'Bicycles', 'price': 2500, 'condition': 'Good',
        'location': 'Krishna Hostel (DoH 1)', 'description': 'New tyres, old bell',
    }

    def test_photo_is_required(self):
        self.assertIn('photo', self.post(photo=None).json())
        pk = self.make()
        self.assertIn('photo', self.request('patch', f'{pk}/', {'photo': None}, self.owner).json())
        self.assertEqual(len(self.files()), 1)

    def test_mistakes(self):
        for name, value in (('price', -1), ('price', 'lots'), ('price', 10 ** 12), ('category', 'Elephants'),
                            ('condition', 'Broken'), ('location', 'Mars'), ('title', ' '), ('title', 'x' * 201)):
            with self.subTest(name, value=value):
                self.assertIn(name, self.post(**{name: value}).json())

    def test_giving_something_away(self):
        self.make(price=0)

    def test_filters(self):
        bicycle = self.make()
        book = self.make(title='Griffiths', category='Books')
        self.assertEqual(self.listed('category=Books'), [book])
        self.assertEqual(self.listed('q=bicycles'), [bicycle])
        self.assertEqual(self.listed('q=griffiths+krishna'), [book])

    def test_choices(self):
        choices = self.request('get', 'choices/').json()
        self.assertIn('Books', choices['categories'])
        self.assertEqual(choices['conditions'], ['Like New', 'Very Good', 'Good', 'Acceptable'])
        self.assertIn('Krishna Hostel (DoH 1)', choices['locations'])

    def test_removing_a_choice_cannot_delete_listings(self):
        self.make()
        with self.assertRaises(ProtectedError):
            ListingType.objects.get(name='Bicycles').delete()

    # --- Offers ---

    def offer(self, pk, amount, user):
        return self.request('put', f'{pk}/offer/', {'amount': amount}, user)

    def offers(self, pk, user=None):
        return self.request('get', f'{pk}/offers/', user=user).json()

    def accept(self, pk, user, amount=None):
        offer = Offer.objects.get(listing=pk)
        data = {'amount': offer.amount if amount is None else amount}
        return self.request('post', f'{pk}/offers/{offer.pk}/accept/', data, user)

    def test_only_the_seller_sees_everyones_offers(self):
        pk = self.make()
        third = User.objects.create_user('third@niser.ac.in', name='Tara Third')
        self.assertEqual(self.offer(pk, 1500, self.other).status_code, 204)
        self.assertEqual(self.offer(pk, 2000, third).status_code, 204)
        self.assertEqual([(each['amount'], each['by']) for each in self.offers(pk, self.owner)], [
            (2000, {'name': 'Tara Third', 'email': 'third@niser.ac.in'}),
            (1500, {'name': 'Oscar Other', 'email': 'other@niser.ac.in'}),
        ])
        self.assertEqual([(each['amount'], each['by'], each['mine']) for each in self.offers(pk, third)], [(2000, None, True)])
        self.assertEqual(self.offers(pk), [])
        self.assertNotIn(b'Tara', self.request('get', f'{pk}/', user=self.owner).content)

    def test_changing_and_withdrawing_an_offer(self):
        pk = self.make()
        for amount in (100, 0, 90):
            self.offer(pk, amount, self.other)
            self.assertEqual([each['amount'] for each in self.offers(pk, self.owner)], [amount])
        self.request('delete', f'{pk}/offer/', user=self.other)
        self.assertEqual(self.offers(pk, self.owner), [])

    def test_offers_that_are_refused(self):
        pk = self.make()
        for amount in (-1, 'lots', 10 ** 12, None, 1.5):
            self.assertIn('amount', self.offer(pk, amount, self.other).json())
        self.assertEqual(self.offer(pk, 100, None).status_code, 401)
        self.assertEqual(self.offer(pk, 100, self.owner).status_code, 400)
        Listing.objects.update(hidden=True)
        self.assertEqual(self.offer(pk, 100, self.other).status_code, 404)
        self.assertEqual(self.request('get', f'{pk}/offers/', user=self.other).status_code, 404)
        Listing.objects.update(hidden=False, sold=True)
        self.assertEqual(self.offer(pk, 100, self.other).status_code, 400)
        self.assertFalse(Offer.objects.exists())

    def test_accepting_an_offer_sells_it(self):
        pk = self.make()
        self.offer(pk, 2000, self.other)
        self.assertEqual(self.accept(pk, self.other).status_code, 403)
        self.assertEqual(self.accept(pk, None).status_code, 401)
        self.assertEqual(self.accept(pk, self.owner, 1999).status_code, 400)
        self.assertFalse(Listing.objects.get().sold)

        self.assertEqual(self.accept(pk, self.owner).status_code, 204)
        self.assertEqual(self.listed(), [])
        buyer = {'name': 'Oscar Other', 'email': 'other@niser.ac.in'}
        for user, sale in (
            (self.owner, {'price': 2000, 'buyer': buyer, 'yours': False}),
            (self.other, {'price': 2000, 'buyer': buyer, 'yours': True}),
            (None, None),
        ):
            post = self.request('get', f'{pk}/', user=user).json()
            self.assertEqual((post['sold'], post['sale']), (True, sale))
        self.assertEqual(self.accept(pk, self.owner).status_code, 400)
        self.assertEqual(self.request('delete', f'{pk}/offer/', user=self.other).status_code, 400)

    def test_not_sold_after_all(self):
        pk = self.make()
        self.offer(pk, 2000, self.other)
        self.accept(pk, self.owner)
        self.request('patch', f'{pk}/', {'description': 'New words'}, self.owner)
        self.assertIsNotNone(Listing.objects.get().buyer)
        self.request('patch', f'{pk}/', {'sold': False}, self.owner)
        listing = Listing.objects.get()
        self.assertEqual((listing.sold, listing.buyer, listing.sold_price), (False, None, None))
        self.assertEqual(len(self.offers(pk, self.owner)), 1)

    def test_offers_are_limited(self):
        pk = self.make()
        with patch('listings.views.TradeThrottle.rate', '1/hour'):
            self.assertEqual([self.offer(pk, 5, self.other).status_code for _ in range(2)], [204, 429])
            self.assertEqual(self.request('get', f'{pk}/offers/', user=self.other).status_code, 200)

    def test_an_offer_of_another_listing_cannot_be_accepted(self):
        mine, theirs = self.make(), self.make(user=self.other)
        self.offer(theirs, 10, self.owner)
        offer = Offer.objects.get()
        response = self.request('post', f'{mine}/offers/{offer.pk}/accept/', {'amount': 10}, self.owner)
        self.assertEqual(response.status_code, 404)
