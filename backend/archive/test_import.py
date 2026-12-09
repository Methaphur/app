import tempfile
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from django.contrib.auth import authenticate
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.core import mail
from django.test import TestCase, override_settings

from app.models import Course, Profile, User

from .importer import Importer
from .models import Comment, Item, Itr

THEN = datetime(2026, 2, 18, tzinfo=timezone.utc)
# As Django 2.2 made them.
OLD_HASH = PBKDF2PasswordHasher().encode('old-password', 'somesalt', 150000)


def user(id, email, **fields):
    return {'id': id, 'email': email, 'name': f'User {id}', 'password': OLD_HASH, 'is_active': True,
            'is_staff': False, 'last_login': THEN, 'date_joined': THEN, **fields}


DATA = {
    'users': [
        user(1, 'Admin@niser.ac.in', is_staff=True),
        user(7, 'someone@gmail.com'),
        user(8, 'never@niser.ac.in', is_active=False, last_login=None),
        user(9, 'banned@niser.ac.in', is_active=False),
    ],
    'profiles': [
        {'user_id': 1, 'school_id': 3, 'batch': 2024, 'prog': 'Int MSc.', 'about': 'Hi'},
        {'user_id': 7, 'school_id': None, 'batch': None, 'prog': 'Anurag', 'about': ''},
        {'user_id': 8, 'school_id': None, 'batch': None, 'prog': '', 'about': ''},
        {'user_id': 9, 'school_id': None, 'batch': 0, 'prog': '', 'about': ''},
    ],
    'schools': [{'id': 3, 'abbr': 'SMS', 'name': 'School of Mathematical Sciences', 'appr': False}],
    'courses': [
        {'id': 5, 'code': 'm101', 'name': 'Mathematics I', 'school_id': 3, 'op_id': 1, 'appr': True},
        {'id': 6, 'code': 'M102', 'name': 'Mathematics II', 'school_id': 3, 'op_id': None, 'appr': False},
    ],
    'itrs': [{'id': 4, 'course_id': 5, 'sem': 'FA', 'year': '0000', 'inst': 'Unknown', 'op_id': 1, 'appr': True}],
    'items': [
        {'id': 1, 'itr_id': 4, 'op_id': 7, 'name': 'Midsem', 'desc': '', 'fl': 'BigRedFox.pdf', 'appr': False, 'time': THEN},
        {'id': 2, 'itr_id': 4, 'op_id': 7, 'name': 'Endsem', 'desc': '', 'fl': 'Missing.jpg', 'appr': True, 'time': THEN},
        {'id': 3, 'itr_id': 4, 'op_id': 7, 'name': 'Evil', 'desc': '', 'fl': '../secret.pdf', 'appr': True, 'time': THEN},
        {'id': 4, 'itr_id': 4, 'op_id': 7, 'name': 'Page', 'desc': '', 'fl': 'Page.html', 'appr': True, 'time': THEN},
    ],
    'comments': [{'id': 1, 'itr_id': 4, 'user_id': 9, 'text': 'Hello', 'posted': THEN, 'vis': True}],
}


class ImportTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.old, self.new = Path(folder.name) / 'old', Path(folder.name) / 'new'
        self.old.mkdir()
        (self.old / 'BigRedFox.pdf').write_bytes(b'%PDF-1.7')
        (self.old / 'Page.html').write_bytes(b'<script>')
        (self.old.parent / 'secret.pdf').write_bytes(b'%PDF-secret')
        settings = override_settings(MEDIA_ROOT=self.new)
        settings.enable()
        self.addCleanup(settings.disable)

    def run_import(self, data=DATA, **options):
        importer = Importer(deepcopy(data), self.old, **options)
        importer.run()
        return importer

    def snapshot(self):
        return [list(m.objects.order_by('pk').values()) for m in (User, Profile, Course, Itr, Item, Comment)]

    def test_old_passwords_still_work(self):
        self.run_import()
        person = authenticate(email='someone@gmail.com', password='old-password')
        self.assertEqual(person.name, 'User 7')
        self.assertEqual(person.date_joined, THEN)

    def test_nobody_becomes_an_admin(self):
        importer = self.run_import()
        self.assertFalse(User.objects.filter(is_staff=True).exists())
        self.assertIn('admin@niser.ac.in was an admin.', ' '.join(importer.notes))

    def test_unconfirmed_accounts_are_left_out_but_banned_ones_stay_banned(self):
        self.run_import()
        self.assertFalse(User.objects.filter(email='never@niser.ac.in').exists())
        self.assertIsNone(authenticate(email='banned@niser.ac.in', password='old-password'))
        self.assertEqual(Comment.objects.get().user.email, 'banned@niser.ac.in')

    def test_profiles(self):
        self.run_import()
        profile = Profile.objects.get(user__email='admin@niser.ac.in')
        self.assertEqual((profile.school.abbr, profile.batch.name, profile.prog), ('SMS', 24, 'Int. M.Sc'))
        self.assertEqual(Profile.objects.get(user__email='someone@gmail.com').prog, '')

    def test_courses_and_files(self):
        importer = self.run_import()
        course = Course.objects.get(code='M101')
        self.assertEqual(course.op.user.email, 'admin@niser.ac.in')
        self.assertFalse(Course.objects.get(code='M102').appr)
        item = Item.objects.get()
        self.assertEqual((item.itr.course, item.op.email, item.time), (course, 'someone@gmail.com', THEN))
        self.assertEqual(Path(item.fl.path).read_bytes(), b'%PDF-1.7')
        self.assertEqual(importer.skipped['items'], 3)
        self.assertEqual([p.name for p in self.new.rglob('*') if p.is_file()], ['BigRedFox.pdf'])

    def test_running_again_changes_nothing(self):
        self.run_import()
        before = self.snapshot()
        again = self.run_import()
        self.assertEqual(sum(again.added.values()), 0)
        self.assertEqual(self.snapshot(), before)

    def test_running_again_keeps_changes_made_here(self):
        self.run_import()
        person = User.objects.get(email='someone@gmail.com')
        person.set_password('new-password')
        person.save()
        Item.objects.update(name='Midsem (corrected)')
        self.run_import()
        self.assertIsNotNone(authenticate(email='someone@gmail.com', password='new-password'))
        self.assertEqual(Item.objects.get().name, 'Midsem (corrected)')

    def test_running_again_after_courses_are_renumbered_adds_no_copies(self):
        self.run_import()
        Course.objects.filter(code='M101').update(code='MAT101', old_code='M101')
        again = self.run_import()
        self.assertEqual(again.added['courses'], 0)
        self.assertEqual(Course.objects.filter(code__in=['M101', 'MAT101']).count(), 1)

    def test_running_again_adds_what_is_new(self):
        self.run_import()
        # Someone joined here meanwhile and took an ID that the old archive also uses.
        local = User.objects.create_user('local@niser.ac.in', name='Local')
        data = deepcopy(DATA)
        data['users'].append(user(local.pk, 'late@niser.ac.in'))
        data['profiles'].append({'user_id': local.pk, 'school_id': None, 'batch': None, 'prog': '', 'about': ''})
        data['items'].append({**data['items'][0], 'id': 9, 'op_id': local.pk, 'fl': 'NewFile.pdf'})
        (self.old / 'NewFile.pdf').write_bytes(b'%PDF-new')
        self.run_import(data)
        self.assertEqual(Item.objects.get(fl='arc/files/NewFile.pdf').op.email, 'late@niser.ac.in')
        local.refresh_from_db()
        self.assertEqual(local.name, 'Local')

    def test_existing_account_with_the_same_email_is_kept(self):
        User.objects.create_user('someone@gmail.com', 'their-new-password', name='Me')
        self.run_import()
        person = User.objects.get(email='someone@gmail.com')
        self.assertTrue(person.check_password('their-new-password'))
        self.assertEqual(Item.objects.get().op, person)

    def test_never_overwrites_a_different_file(self):
        target = self.new / 'arc/files/BigRedFox.pdf'
        target.parent.mkdir(parents=True)
        target.write_bytes(b'%PDF-something else')
        importer = self.run_import()
        self.assertEqual(target.read_bytes(), b'%PDF-something else')
        self.assertIn('clashes', ' '.join(importer.notes))

    def test_dry_run_changes_nothing(self):
        importer = self.run_import(dry_run=True)
        self.assertEqual(importer.added['items'], 1)
        self.assertEqual(self.snapshot(), [[]] * 6)
        self.assertFalse(self.new.exists())

    def test_sends_no_email(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.run_import()
        self.assertEqual(mail.outbox, [])
