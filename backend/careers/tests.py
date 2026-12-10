from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone
from django.utils.timezone import localdate

from app.post_tests import PostHelpers, PostTests

from .models import CATEGORIES, Opportunity, Saved


def day(days):
    """Some days from now, or ago."""
    return str(localdate() + timedelta(days=days))


DETAILS = {
    'category': 'Internship', 'title': 'Summer research programme', 'organisation': 'Institute of Mathematics',
    'description': 'For third-year students', 'link': 'https://example.org/apply', 'deadline': day(30),
}


class OpportunityTests(PostTests, TestCase):
    path = '/api/careers/'
    model = Opportunity
    finished = 'closed'
    details = DETAILS

    # The rest are optional.
    def test_every_detail_is_required(self):
        for name in ('category', 'title', 'organisation', 'description'):
            with self.subTest(name):
                self.assertIn(name, self.post(**{name: None}).json())

    def test_link_deadline_and_photo_are_optional(self):
        for empty in (None, ''):
            with self.subTest(empty):
                post = self.request('get', f'{self.make(link=empty, deadline=empty, photo=None)}/').json()
                self.assertEqual((post['link'], post['deadline'], post['photo']), ('', None, None))

    def test_link_deadline_and_photo_can_be_removed(self):
        changes = {'link': '', 'deadline': '', 'photo': None}
        pk = self.make()
        self.assertEqual(self.request('patch', f'{pk}/', changes, self.owner).status_code, 200)
        post = self.request('get', f'{pk}/').json()
        self.assertEqual((post['link'], post['deadline'], post['photo']), ('', None, None))
        self.assertEqual(self.files(), [])
        # In a form too.
        pk = self.make()
        self.request('patch', f'{pk}/', {'link': '', 'deadline': '', 'photo': self.photo()}, self.owner, files=True)
        post = self.request('get', f'{pk}/').json()
        self.assertEqual((post['link'], post['deadline']), ('', None))

    def test_mistakes(self):
        for name, value in (('category', 'Holiday'), ('title', ' '), ('title', 'x' * 201), ('organisation', ' '),
                            ('description', 'x' * 5001), ('deadline', 'x'), ('deadline', day(-1))):
            with self.subTest(name, value=value):
                self.assertIn(name, self.post(**{name: value}).json())

    def test_links(self):
        for link, saved in (('example.org/a?b=c', 'https://example.org/a?b=c'), ('http://example.org', 'http://example.org')):
            with self.subTest(link):
                self.assertEqual(self.request('get', f'{self.make(link=link)}/').json()['link'], saved)
        for link in ('javascript:alert(1)', 'javascript://example.org/%0aalert(1)', 'ftp://example.org', 'see the poster',
                     'data:text/html,x', f'https://example.org/{"x" * 500}'):
            with self.subTest(link):
                self.assertIn('link', self.post(link=link).json())

    def test_can_still_edit_once_the_deadline_has_passed(self):
        pk = self.make()
        Opportunity.objects.update(deadline=day(-3))
        for deadline, status in ((day(-3), 200), (day(-2), 400), (day(0), 200)):
            response = self.request('patch', f'{pk}/', {'description': 'New words', 'deadline': deadline}, self.owner)
            self.assertEqual(response.status_code, status)

    def test_filters(self):
        for category in CATEGORIES:
            pk = self.make(category=category)
            self.assertEqual(self.listed(f'category={category}'), [pk])
        self.assertEqual(len(self.listed('q=mathematics+summer')), len(CATEGORIES))

    def test_soonest_deadline_first(self):
        undated, later, today, sooner = (self.make(deadline=deadline) for deadline in (None, day(9), day(0), day(2)))
        self.assertEqual(self.listed(), [today, sooner, later, undated])
        # But yours are newest first, like everywhere else.
        self.assertEqual(self.listed('mine=1', self.owner), [sooner, today, later, undated])

    def test_leaves_the_list_after_the_deadline(self):
        pk = self.make()
        Opportunity.objects.update(deadline=day(-1))
        self.assertEqual(self.listed(), [])
        self.assertEqual(self.listed('mine=1', self.owner), [pk])
        self.assertEqual(self.request('get', f'{pk}/').status_code, 200)

    def test_leaves_the_list_eventually_without_a_deadline(self):
        pk = self.make(deadline=None)
        Opportunity.objects.update(created=timezone.now() - timedelta(days=89))
        self.assertEqual(self.listed(), [pk])
        Opportunity.objects.update(created=timezone.now() - timedelta(days=91))
        self.assertEqual(self.listed(), [])


class SavedTests(PostHelpers, TestCase):
    path = '/api/careers/'
    details = DETAILS

    def save(self, pk, on=True, user='other'):
        return self.request('put', f'{pk}/saved/', {'on': on}, self.other if user == 'other' else user)

    def saved(self, pk, user):
        return self.request('get', f'{pk}/', user=user).json()['saved']

    def test_saving(self):
        pk, unsaved = self.make(), self.make()
        for _ in range(2):
            self.assertEqual(self.save(pk).status_code, 204)
        self.assertTrue(self.saved(pk, self.other))
        self.assertFalse(self.saved(unsaved, self.other))
        self.assertEqual(self.listed('saved=1', self.other), [pk])
        for _ in range(2):
            self.assertEqual(self.save(pk, False).status_code, 204)
        self.assertFalse(self.saved(pk, self.other))
        self.assertEqual(self.listed('saved=1', self.other), [])

    def test_nobody_else_can_tell(self):
        pk = self.make()
        self.save(pk)
        for user in (None, self.owner):
            with self.subTest(user=user):
                self.assertFalse(self.saved(pk, user))
                self.assertEqual(self.listed('saved=1', user), [])
                self.assertNotIn(b'Oscar', self.request('get', f'{pk}/', user=user).content)

    def test_needs_login_and_a_choice(self):
        pk = self.make()
        self.assertEqual(self.save(pk, user=None).status_code, 401)
        self.assertEqual(self.request('put', f'{pk}/saved/', {}, self.other).status_code, 400)
        self.assertEqual(self.save(pk + 1).status_code, 404)
        self.assertFalse(Saved.objects.exists())

    def test_cannot_set_it_by_editing(self):
        pk = self.make(saved=True)
        self.request('patch', f'{pk}/', {'saved': True}, self.owner)
        self.assertFalse(Saved.objects.exists())

    def test_saved_ones_stay_after_they_end(self):
        pk = self.make()
        self.save(pk)
        Opportunity.objects.update(deadline=day(-1), closed=True)
        self.assertEqual(self.listed('saved=1', self.other), [pk])
        self.assertEqual(self.listed('', self.other), [])

    def test_but_not_if_hidden(self):
        pk, other = self.make(), self.make()
        self.save(pk)
        Opportunity.objects.update(hidden=True)
        self.assertEqual(self.listed('saved=1', self.other), [])
        self.assertEqual(self.save(other).status_code, 404)

    def test_saving_is_limited(self):
        pk = self.make()
        with patch('careers.views.SaveThrottle.rate', '2/hour'):
            self.assertEqual([self.save(pk).status_code for _ in range(3)], [204, 204, 429])
