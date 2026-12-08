"""Tests that Lost & Found and Listings must both pass. Each runs them from its own tests.py."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart
from knox.models import get_token_model

from .models import User
from .test_photos import make_photo


class PostTests:
    # Where the API is, such as /api/lnf/
    path = None
    model = None
    # What to post, besides a photo.
    details = {}
    # The field that says a post is finished with.
    finished = None
    # A field that search looks in.
    text_field = 'description'

    def setUp(self):
        cache.clear()
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        media_settings = override_settings(MEDIA_ROOT=media.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.owner = User.objects.create_user('owner@niser.ac.in', name='Olive Owner')
        self.other = User.objects.create_user('other@niser.ac.in', name='Oscar Other')

    # --- Helpers ---

    def request(self, method, path='', data=None, user=None, files=False):
        kwargs = {} if files or method == 'get' else {'content_type': 'application/json'}
        if user:
            _, token = get_token_model().objects.create(user)
            kwargs['headers'] = {'authorization': f'Token {token}'}
        if files and method == 'patch':
            data, kwargs['content_type'] = encode_multipart(BOUNDARY, data), MULTIPART_CONTENT
        with self.captureOnCommitCallbacks(execute=True):
            return getattr(self.client, method)(f'{self.path}{path}', data, **kwargs)

    def photo(self, content=None):
        return SimpleUploadedFile('photo.jpg', make_photo() if content is None else content)

    def post(self, user='owner', **changes):
        data = {**self.details, 'photo': self.photo(), **changes}
        user = self.owner if user == 'owner' else user
        return self.request('post', data={k: v for k, v in data.items() if v is not None}, user=user, files=True)

    def make(self, **changes):
        response = self.post(**changes)
        self.assertEqual(response.status_code, 201, response.content)
        return response.json()['id']

    def listed(self, query='', user=None):
        return [each['id'] for each in self.request('get', f'?{query}', user=user).json()['results']]

    def files(self):
        return sorted(str(path) for path in Path(settings.MEDIA_ROOT).rglob('*.jpg'))

    # --- Posting ---

    def test_post_appears(self):
        pk = self.make()
        self.assertEqual(self.listed(), [pk])
        post = self.request('get', f'{pk}/').json()
        for name, value in self.details.items():
            self.assertEqual(post[name], value)
        self.assertEqual(self.model.objects.get().op, self.owner.profile)

    def test_posting_needs_login(self):
        self.assertEqual(self.post(user=None).status_code, 401)
        self.assertFalse(self.model.objects.exists())

    def test_every_detail_is_required(self):
        for name in self.details:
            with self.subTest(name):
                response = self.post(**{name: None})
                self.assertEqual(response.status_code, 400)
                self.assertIn(name, response.json())

    def test_cannot_post_as_someone_else_or_choose_to_be_hidden(self):
        pk = self.make(op=self.other.profile.pk, hidden=True)
        post = self.model.objects.get(pk=pk)
        self.assertEqual((post.op, post.hidden), (self.owner.profile, False))

    def test_posting_is_limited(self):
        with patch('app.posts.PostThrottle.rate', '2/hour'):
            self.assertEqual([self.post().status_code for _ in range(3)], [201, 201, 429])
            self.assertEqual(self.request('get', user=self.owner).status_code, 200)

    # --- Contact details ---

    def test_logged_out_visitors_never_get_contact_details(self):
        pk = self.make()
        for path in ('', f'{pk}/', '?q=a', '?mine=1'):
            with self.subTest(path):
                response = self.request('get', path)
                self.assertEqual(response.status_code, 200)
                for secret in (b'owner@', b'Olive', b'niser.ac.in'):
                    self.assertNotIn(secret, response.content)

    def test_a_bad_token_gets_no_contact_details(self):
        pk = self.make()
        response = self.client.get(f'{self.path}{pk}/', headers={'authorization': 'Token wrong'})
        self.assertEqual(response.status_code, 401)
        self.assertNotIn(b'owner@', response.content)

    def test_logged_in_people_get_contact_details(self):
        pk = self.make()
        post = self.request('get', f'{pk}/', user=self.other).json()
        self.assertEqual(post['contact'], {'name': 'Olive Owner', 'email': 'owner@niser.ac.in'})

    def test_lists_never_have_contact_details(self):
        self.make()
        for query in ('', '?mine=1'):
            self.assertNotIn(b'owner@', self.request('get', query, user=self.owner).content)

    # --- Changing and deleting ---

    def test_owner_can_edit(self):
        pk = self.make()
        self.assertTrue(self.request('get', f'{pk}/', user=self.owner).json()['mine'])
        response = self.request('patch', f'{pk}/', {self.text_field: 'New words'}, self.owner)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.request('get', f'{pk}/').json()[self.text_field], 'New words')

    def test_nobody_else_can_edit_or_delete(self):
        pk = self.make()
        self.assertFalse(self.request('get', f'{pk}/', user=self.other).json()['mine'])
        before = self.model.objects.values().get()
        for user, status in ((self.other, 403), (None, 401)):
            for method, data in (
                ('patch', {self.text_field: 'Vandalised'}), ('patch', {self.finished: True}),
                ('put', {**self.details, self.text_field: 'Vandalised'}), ('delete', None),
            ):
                with self.subTest(user=user, method=method):
                    response = self.request(method, f'{pk}/', data, user)
                    self.assertIn(response.status_code, (status, 405) if method == 'put' else (status,))
            response = self.request('patch', f'{pk}/', {'photo': self.photo()}, user, files=True)
            self.assertEqual(response.status_code, status)
        self.assertEqual(self.model.objects.values().get(), before)
        self.assertEqual(len(self.files()), 1)

    def test_cannot_give_a_post_away_or_unhide_it(self):
        pk = self.make()
        self.model.objects.update(hidden=True)
        self.request('patch', f'{pk}/', {'op': self.other.profile.pk, 'hidden': False}, self.owner)
        post = self.model.objects.get()
        self.assertEqual((post.op, post.hidden), (self.owner.profile, True))

    def test_finished_posts_leave_the_list(self):
        pk = self.make()
        self.request('patch', f'{pk}/', {self.finished: True}, self.owner)
        self.assertEqual(self.listed(), [])
        self.assertEqual(self.listed('mine=1', self.owner), [pk])
        self.assertTrue(self.request('get', f'{pk}/').json()[self.finished])
        self.request('patch', f'{pk}/', {self.finished: False}, self.owner)
        self.assertEqual(self.listed(), [pk])

    def test_owner_can_delete(self):
        pk = self.make()
        self.assertEqual(self.request('delete', f'{pk}/', user=self.owner).status_code, 204)
        self.assertEqual(self.request('get', f'{pk}/').status_code, 404)
        self.assertEqual(self.files(), [])

    # --- Photos ---

    def test_photo_is_cleaned_and_can_be_fetched(self):
        pk = self.make(photo=self.photo(make_photo((3000, 2000), format='PNG')))
        post = self.request('get', f'{pk}/').json()
        self.assertRegex(post['photo'], r'^/media/.+/[0-9a-f]{32}\.jpg$')
        self.assertEqual(self.model.objects.get().photo.width, 1280)

    def test_bad_photos_are_rejected(self):
        for content in (b'<script>', b''):
            response = self.post(photo=self.photo(content))
            self.assertEqual(response.status_code, 400)
            self.assertIn('photo', response.json())
        self.assertEqual(self.files(), [])

    def test_replacing_a_photo_deletes_the_old_one(self):
        pk = self.make()
        old = self.files()
        response = self.request('patch', f'{pk}/', {'photo': self.photo()}, self.owner, files=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(self.files()), 1)
        self.assertNotEqual(self.files(), old)

    def test_editing_the_words_keeps_the_photo(self):
        pk = self.make()
        old = self.files()
        self.request('patch', f'{pk}/', {self.text_field: 'New words'}, self.owner)
        self.assertEqual(self.files(), old)
        self.assertTrue(self.model.objects.get().photo)

    def test_deleting_a_user_deletes_their_posts_and_photos(self):
        self.make()
        with self.captureOnCommitCallbacks(execute=True):
            self.owner.delete()
        self.assertFalse(self.model.objects.exists())
        self.assertEqual(self.files(), [])

    # --- Finding ---

    def test_newest_first_in_pages(self):
        made = [self.make() for _ in range(3)]
        with patch('rest_framework.pagination.PageNumberPagination.page_size', 2):
            first = self.request('get').json()
            self.assertEqual([each['id'] for each in first['results']], [made[2], made[1]])
            self.assertTrue(first['next'])
            self.assertEqual(self.listed('page=2'), [made[0]])

    def test_mine(self):
        mine = self.make()
        self.make(user=self.other)
        self.assertEqual(self.listed('mine=1', self.owner), [mine])
        self.assertEqual(self.listed('mine=1'), [])

    def test_search_needs_every_word_in_any_case(self):
        pk = self.make(**{self.text_field: 'A shiny Teapot with a chipped spout'})
        self.make(**{self.text_field: 'A dull teapot'})
        self.assertEqual(self.listed('q=SHINY+teapot'), [pk])
        self.assertEqual(self.listed('q=shiny+kettle'), [])
        self.assertEqual(len(self.listed('q=teapot')), 2)

    def test_the_list_does_not_query_per_post(self):
        def count():
            with self.assertNumQueries(2):
                self.request('get')
        self.make()
        count()
        for _ in range(3):
            self.make(user=self.other)
        count()

    # --- Moderation ---

    def test_hidden_posts_are_only_seen_by_their_owner(self):
        pk = self.make()
        self.model.objects.update(hidden=True)
        for user in (None, self.other):
            self.assertEqual(self.listed(user=user), [])
            self.assertEqual(self.request('get', f'{pk}/', user=user).status_code, 404)
        self.assertEqual(self.listed(user=self.owner), [])
        self.assertEqual(self.listed('mine=1', self.owner), [pk])
        self.assertTrue(self.request('get', f'{pk}/', user=self.owner).json()['hidden'])

    def test_admins_can_hide_and_delete(self):
        pk = self.make()
        self.client.force_login(User.objects.create_superuser('admin@niser.ac.in', name='Admin'))
        admin = f'/admin/{self.model._meta.app_label}/{self.model._meta.model_name}/'
        for page in ('', f'{pk}/change/'):
            self.assertEqual(self.client.get(admin + page).status_code, 200)
        self.client.post(admin, {
            'form-TOTAL_FORMS': 1, 'form-INITIAL_FORMS': 1, 'form-0-id': pk, 'form-0-hidden': 'on', '_save': 'Save',
        })
        self.assertTrue(self.model.objects.get().hidden)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(f'{admin}{pk}/delete/', {'post': 'yes'})
        self.assertFalse(self.model.objects.exists())
        self.assertEqual(self.files(), [])
