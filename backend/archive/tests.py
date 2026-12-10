from django.core import mail
from django.test import TestCase

from app.models import Course, School, User

from .models import Comment, CommentReport, Item, ItemReport, Itr


def make_course(code='M101', **fields):
    school, _ = School.objects.get_or_create(abbr='SMS', defaults={'name': 'School of Mathematical Sciences'})
    return Course.objects.create(**{'code': code, 'name': 'Mathematics I', 'school': school, 'appr': True, **fields})


def make_itr(course, **fields):
    return Itr.objects.create(**{'course': course, 'sem': 'FA', 'year': '2024', 'inst': 'A Teacher', 'appr': True, **fields})


def make_item(itr, **fields):
    return Item.objects.create(**{'itr': itr, 'name': 'Midsem', 'fl': 'arc/files/BigRedFox.pdf', **fields})


class ModelTests(TestCase):
    def test_deleting_a_user_keeps_their_uploads(self):
        user = User.objects.create_user('a@niser.ac.in', name='A')
        itr = make_itr(make_course(op=user.profile), op=user)
        item = make_item(itr, op=user)
        user.delete()
        item.refresh_from_db()
        self.assertIsNone(item.op)

    def test_labels(self):
        course = make_course()
        self.assertEqual(make_itr(course).label, 'Fall 2024')
        self.assertEqual(make_itr(course, year='0000').label, 'Year unknown')
        self.assertEqual(make_itr(course, year='1201').label, 'Year unknown')

    def test_saving_sends_no_email(self):
        make_itr(make_course(appr=False), appr=False)
        self.assertEqual(mail.outbox, [])


class AdminTests(TestCase):
    def test_every_page_opens(self):
        admin = User.objects.create_superuser('admin@niser.ac.in', name='Admin')
        self.client.force_login(admin)
        item = make_item(make_itr(make_course()), op=admin)
        comment = Comment.objects.create(user=admin, itr=item.itr, text='Hello')
        objects = [item, item.itr, comment,
                   ItemReport.objects.create(user=admin, item=item, typ='sp'),
                   CommentReport.objects.create(user=admin, comment=comment, typ='sp')]
        for obj in objects:
            name = obj._meta.model_name
            for page in ('', 'add/', f'{obj.pk}/change/'):
                with self.subTest(f'{name}/{page}'):
                    self.assertEqual(self.client.get(f'/admin/archive/{name}/{page}').status_code, 200)
