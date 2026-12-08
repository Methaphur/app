from django.db.models import ProtectedError
from django.test import TestCase

from app.post_tests import PostTests

from .models import Listing, ListingType


class ListingTests(PostTests, TestCase):
    path = '/api/listings/'
    model = Listing
    finished = 'sold'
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
