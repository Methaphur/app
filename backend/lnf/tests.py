from datetime import timedelta

from django.test import TestCase
from django.utils.timezone import localdate

from app.post_tests import PostTests

from .models import Item


class LnfTests(PostTests, TestCase):
    path = '/api/lnf/'
    model = Item
    finished = 'claimed'
    details = {
        'kind': 'Found', 'category': 'Umbrella', 'location': 'Library', 'date': '2026-12-01',
        'description': 'Black, with a wooden handle',
    }

    # Today, unless told.
    def test_every_detail_is_required(self):
        today = self.make(date=None)
        self.assertEqual(Item.objects.get(pk=today).date, localdate())
        for name in ('kind', 'category', 'location', 'description'):
            with self.subTest(name):
                self.assertIn(name, self.post(**{name: None}).json())

    def test_photo_is_optional_and_can_be_removed(self):
        pk = self.make(photo=None)
        self.assertIsNone(self.request('get', f'{pk}/').json()['photo'])
        pk = self.make()
        self.assertEqual(self.request('patch', f'{pk}/', {'photo': None}, self.owner).status_code, 200)
        self.assertIsNone(self.request('get', f'{pk}/').json()['photo'])
        self.assertEqual(self.files(), [])

    def test_mistakes(self):
        tomorrow = str(localdate() + timedelta(days=1))
        for name, value in (('kind', 'Stolen'), ('category', ' '), ('category', 'x' * 201), ('date', tomorrow),
                            ('date', 'x'), ('location', ' '), ('description', 'x' * 2001)):
            with self.subTest(name, value=value):
                self.assertIn(name, self.post(**{name: value}).json())

    def test_people_say_what_it_is_in_their_own_words(self):
        pk = self.make(category='Blue Milton flask with a dent')
        self.assertEqual(self.request('get', f'{pk}/').json()['category'], 'Blue Milton flask with a dent')
        self.assertEqual(self.listed('q=milton'), [pk])

    def test_filters(self):
        found = self.make()
        lost = self.make(kind='Lost', category='Keys')
        self.assertEqual(self.listed('kind=Lost'), [lost])
        self.assertEqual(self.listed('kind=Lost&q=umbrella'), [])
        self.assertEqual(self.listed('q=umbrella+library'), [found])
