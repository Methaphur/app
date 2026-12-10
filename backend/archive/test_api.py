import tempfile
from io import BytesIO, StringIO
from pathlib import Path
from smtplib import SMTPException
from unittest.mock import patch

from datetime import timedelta

from django.core import mail
from django.core.management import call_command
from django.core.cache import cache
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from knox.models import get_token_model
from PIL import Image, PdfParser

from app.models import Batch, Course, School, User

from .models import Comment, CommentReport, CourseOpens, Item, ItemReport, Itr, LeaderboardRound
from .popular import monday
from .tests import make_course, make_item, make_itr

PDF = b'%PDF-1.7 pretend'


@override_settings(MANAGERS=[('Mod', 'mod@niser.ac.in')], NGINX_SENDS_FILES=False)
class ArchiveTestCase(TestCase):
    def setUp(self):
        cache.clear()
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        settings = override_settings(MEDIA_ROOT=media.name)
        settings.enable()
        self.addCleanup(settings.disable)

        self.course = make_course()
        self.itr = make_itr(self.course)
        self.user = User.objects.create_user('a@niser.ac.in', name='A Student')
        self.other = User.objects.create_user('b@niser.ac.in', name='B Student')

    def request(self, method, path, data=None, user=None, files=False):
        kwargs = {}
        if user:
            _, token = get_token_model().objects.create(user)
            kwargs['headers'] = {'authorization': f'Token {token}'}
        if not files:
            kwargs['content_type'] = 'application/json'
        with self.captureOnCommitCallbacks(execute=True):
            return getattr(self.client, method)(f'/api/archive/{path}', data, **kwargs)

    def upload(self, name='x.pdf', content=PDF, user='default', itr=None, **data):
        return self.request(
            'post', f'semesters/{(itr or self.itr).pk}/files/',
            {'name': 'Midsem', 'file': SimpleUploadedFile(name, content), **data},
            user=self.user if user == 'default' else user, files=True,
        )


class BrowseTests(ArchiveTestCase):
    def test_course_list(self):
        make_item(self.itr)
        make_item(make_itr(self.course, year='2025', appr=False))
        make_course('M999', appr=False)
        data = self.request('get', 'courses/').json()
        self.assertEqual(data['schools'], [{'abbr': 'SMS', 'name': 'School of Mathematical Sciences'}])
        self.assertEqual(data['courses'], [
            {'code': 'M101', 'formerly': '', 'name': 'Mathematics I', 'school': 'SMS', 'instructors': ['A Teacher'], 'files': 1},
        ])

    def test_course_list_names_each_instructor_once(self):
        make_itr(self.course, year='2025', inst='Someone')
        make_itr(self.course, year='2023', inst='A Teacher ')
        make_itr(self.course, year='2022', inst='Unknown')
        make_itr(self.course, year='2021', inst='Hidden', appr=False)
        [summary] = self.request('get', 'courses/').json()['courses']
        self.assertEqual(summary['instructors'], ['A Teacher', 'Someone'])

    def test_a_renumbered_course_is_found_by_its_old_code_too(self):
        Course.objects.filter(pk=self.course.pk).update(code='MAT101', old_code='M101')
        [summary] = self.request('get', 'courses/').json()['courses']
        self.assertEqual((summary['code'], summary['formerly']), ('MAT101', 'M101'))
        for code in ('MAT101', 'm101'):
            with self.subTest(code):
                data = self.request('get', f'courses/{code}/').json()
                self.assertEqual((data['code'], data['formerly']), ('MAT101', 'M101'))
        data = {'sem': 'SP', 'year': 2025, 'instructor': 'Someone'}
        self.assertEqual(self.request('post', 'courses/m101/semesters/', data, self.user).status_code, 204)
        self.assertTrue(Itr.objects.filter(course=self.course, sem='SP', year='2025').exists())

    def test_a_new_code_wins_over_an_old_one(self):
        make_course('P101', name='Physics I', old_code='M101')
        Course.objects.filter(pk=self.course.pk).update(code='M101')
        self.assertEqual(self.request('get', 'courses/M101/').json()['name'], 'Mathematics I')

    def test_course_lists_semesters_newest_first(self):
        make_itr(self.course, year='0000', inst='Unknown')
        make_itr(self.course, sem='SP', year='2024')
        make_itr(self.course, sem='SP', year='2025')
        make_itr(self.course, year='2026', appr=False)
        data = self.request('get', 'courses/m101/').json()
        self.assertEqual([s['label'] for s in data['semesters']],
                         ['Spring 2025', 'Fall 2024', 'Spring 2024', 'Year unknown'])
        self.assertEqual([s['instructor'] for s in data['semesters']], ['A Teacher'] * 3 + [''])

    def test_a_file_missing_from_the_disk_does_not_break_the_course(self):
        make_item(self.itr, fl='arc/files/Gone.pdf', desc='Imported from old_name.pdf')
        [file] = self.request('get', 'courses/M101/').json()['semesters'][0]['files']
        self.assertIsNone(file['size'])
        self.assertEqual(file['description'], '')

    def test_an_imported_file_shows_its_note_but_not_its_old_name(self):
        make_item(self.itr, desc='Also P704.\n\nImported from p304&p704_midsem_.pdf')
        [file] = self.request('get', 'courses/M101/').json()['semesters'][0]['files']
        self.assertEqual(file['description'], 'Also P704.')
        self.assertEqual(self.client.get(file['url']).status_code, 404)

    def test_unapproved_things_are_hidden(self):
        hidden = make_course('M999', appr=False)
        itr = make_itr(hidden)
        item = make_item(itr)
        item.fl.save('a.pdf', ContentFile(PDF))
        for path in ('courses/M999/', f'semesters/{itr.pk}/comments/', f'files/{item.pk}/x.pdf'):
            with self.subTest(path):
                self.assertEqual(self.request('get', path).status_code, 404)
        self.assertEqual(self.upload(itr=itr).status_code, 404)

    def test_course_page_does_not_query_per_file(self):
        def count():
            with self.assertNumQueries(3):
                self.request('get', 'courses/M101/')
        count()
        for n in range(5):
            make_item(make_itr(self.course, year=str(2010 + n)), name=f'Quiz {n}')
        count()


class DownloadTests(ArchiveTestCase):
    def test_pdf_opens_in_the_browser_under_a_sensible_name(self):
        url = self.upload(name='scan0001.PDF').json()['url']
        self.assertTrue(url.endswith('/m101-midsem-fall-2024.pdf'))
        response = self.client.get(url)
        self.assertEqual(b''.join(response.streaming_content), PDF)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertEqual(response['Content-Disposition'], 'inline; filename="m101-midsem-fall-2024.pdf"')

    def test_documents_are_only_downloaded(self):
        response = self.client.get(self.upload(name='a.docx', content=b'x').json()['url'])
        self.assertEqual(response['Content-Type'], 'application/octet-stream')
        self.assertTrue(response['Content-Disposition'].startswith('attachment'))

    def test_even_an_html_file_that_got_in_somehow_is_only_downloaded(self):
        item = make_item(self.itr)
        item.fl.save('evil.html', ContentFile(b'<script>'))
        response = self.client.get(f'/api/archive/files/{item.pk}/x.pdf')
        self.assertEqual(response['Content-Type'], 'application/octet-stream')
        self.assertTrue(response['Content-Disposition'].startswith('attachment'))

    @override_settings(NGINX_SENDS_FILES=True)
    def test_nginx_is_told_which_file_to_send(self):
        item = make_item(self.itr)
        response = self.client.get(f'/api/archive/files/{item.pk}/x.pdf')
        self.assertEqual(response['X-Accel-Redirect'], '/protected/arc/files/BigRedFox.pdf')


class UploadTests(ArchiveTestCase):
    def test_upload_appears_at_once(self):
        response = self.upload(description='Solutions on page 3')
        self.assertEqual(response.status_code, 201)
        [file] = self.request('get', 'courses/M101/').json()['semesters'][0]['files']
        self.assertEqual((file['name'], file['type'], file['size'], file['description']),
                         ('Midsem', 'pdf', len(PDF), 'Solutions on page 3'))
        item = Item.objects.get()
        self.assertEqual(item.op, self.user)
        self.assertRegex(item.fl.name, r'^arc/files/[A-Za-z]+\.pdf$')

    def test_files_say_who_uploaded_them_unless_they_chose_not_to(self):
        self.upload(name='named.pdf')
        self.upload(name='hidden.pdf', anonymous='true')
        make_item(self.itr, name='Recovered')
        files = self.request('get', 'courses/M101/').json()['semesters'][0]['files']
        self.assertEqual([(each['name'], each['uploader']) for each in files],
                         [('Midsem', 'A Student'), ('Midsem', ''), ('Recovered', '')])
        self.assertEqual(Item.objects.get(anonymous=True).op, self.user)
        self.assertEqual(self.upload(name='x.pdf').json()['uploader'], 'A Student')

    def test_needs_login(self):
        self.assertEqual(self.upload(user=None).status_code, 401)

    def test_rejects_unwanted_files(self):
        for name, content in (('a.html', b'<script>'), ('a.svg', b'<svg>'), ('a.exe', b'MZ'), ('a', b'x'),
                              ('a.pdf.html', PDF), ('a.pdf', b'<script>'), ('a.png', PDF), ('a.pdf', b'')):
            with self.subTest(name=name, content=content):
                response = self.upload(name, content)
                self.assertEqual(response.status_code, 400)
                self.assertIn('file', response.json())
        self.assertFalse(Item.objects.exists())

    def test_rejects_huge_files(self):
        with patch('archive.uploads.MAX_BYTES', 10):
            self.assertIn('file', self.upload().json())

    def test_path_in_the_file_name_is_ignored(self):
        self.upload('../../evil.pdf')
        path = Path(Item.objects.get().fl.path)
        self.assertEqual(path.parent.name, 'files')

    def test_uploads_are_limited(self):
        with patch('archive.views.ArchiveThrottle.rate', '2/hour'):
            self.assertEqual([self.upload().status_code for _ in range(3)], [201, 201, 429])
            self.assertEqual(self.request('get', 'courses/', user=self.user).status_code, 200)


def photo(width=300, height=400, color='white', format='JPEG', turn=False):
    """A photo, as a phone might save it: turn=True stores it sideways, with a note to turn it."""
    image = Image.new('RGBA' if format == 'PNG' else 'RGB', (width, height), color)
    exif = Image.Exif()
    if turn:
        exif[0x0112] = 6  # Rotate 90° clockwise to show.
    output = BytesIO()
    image.save(output, format, exif=exif)
    return output.getvalue()


def page_sizes(pdf):
    """Each page's width and height, in points, in order."""
    parser = PdfParser.PdfParser(buf=pdf)
    return [tuple(round(n) for n in parser.read_indirect(page)[b'MediaBox'][2:]) for page in parser.pages]


class PageTests(ArchiveTestCase):
    def upload_pages(self, *pages, **data):
        return self.request(
            'post', f'semesters/{self.itr.pk}/files/',
            {'name': 'Midsem', 'pages': [SimpleUploadedFile(name, content) for name, content in pages], **data},
            user=self.user, files=True,
        )

    def test_photos_become_one_pdf_in_order(self):
        response = self.upload_pages(
            ('1.jpg', photo(300, 400)),
            ('2.png', photo(800, 400, color=(0, 0, 0, 0), format='PNG')),
            ('3.jpg', photo(400, 300, turn=True)),
            ('4.webp', photo(3000, 4000, format='WEBP')),
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['type'], 'pdf')
        item = Item.objects.get()
        self.assertRegex(item.fl.name, r'^arc/files/[A-Za-z]+\.pdf$')
        # The long side is A4's, 842 points. The third was stored sideways.
        self.assertEqual(page_sizes(item.fl.read()), [(631, 842), (842, 421), (631, 842), (631, 842)])

    def test_one_photo_is_a_pdf_too(self):
        self.assertEqual(self.upload_pages(('only.jpg', photo())).status_code, 201)
        self.assertEqual(len(page_sizes(Item.objects.get().fl.read())), 1)

    def test_only_photos(self):
        response = self.upload_pages(('1.jpg', photo()), ('2.pdf', PDF))
        self.assertEqual(response.status_code, 400)
        self.assertIn('page 2', response.json()['pages'][0])
        self.assertFalse(Item.objects.exists())

    def test_a_damaged_photo_names_its_page(self):
        response = self.upload_pages(('1.jpg', photo()), ('2.jpg', b'\xff\xd8\xff not really'))
        self.assertEqual(response.status_code, 400)
        self.assertIn('Page 2', response.json()['pages'][0])
        self.assertFalse(Item.objects.exists())

    def test_a_limit_on_pages_and_size(self):
        small = photo(10, 10)
        self.assertEqual(self.upload_pages(*[(f'{n}.jpg', small) for n in range(30)]).status_code, 201)
        response = self.upload_pages(*[(f'{n}.jpg', small) for n in range(31)])
        self.assertEqual(response.json()['pages'], ['Up to 30 photos at a time.'])
        with patch('archive.uploads.MAX_BYTES', len(small)):
            self.assertIn('too big together', self.upload_pages(('1.jpg', small), ('2.jpg', small)).json()['pages'][0])

    def test_a_file_or_pages(self):
        both = self.request(
            'post', f'semesters/{self.itr.pk}/files/',
            {'name': 'Midsem', 'file': SimpleUploadedFile('x.pdf', PDF), 'pages': [SimpleUploadedFile('1.jpg', photo())]},
            user=self.user, files=True,
        )
        self.assertIn('file', both.json())
        neither = self.request('post', f'semesters/{self.itr.pk}/files/', {'name': 'Midsem'}, user=self.user, files=True)
        self.assertEqual(neither.json(), {'file': ['Choose a file.']})
        self.assertFalse(Item.objects.exists())


class SuggestTests(ArchiveTestCase):
    def test_course_waits_for_approval(self):
        data = {'code': 'cse421', 'name': 'Machine Learning', 'school': 'SMS'}
        self.assertEqual(self.request('post', 'courses/', data).status_code, 401)
        self.assertEqual(self.request('post', 'courses/', data, self.user).status_code, 204)
        course = Course.objects.get(code='CSE421')
        self.assertEqual((course.appr, course.op), (False, self.user.profile))
        self.assertEqual(mail.outbox[0].to, ['mod@niser.ac.in'])
        self.assertIn('already suggested', self.request('post', 'courses/', data, self.user).json()['code'][0])

    def test_cannot_suggest_a_course_under_its_old_code(self):
        Course.objects.filter(pk=self.course.pk).update(code='MAT101', old_code='M101')
        data = {'code': 'm101', 'name': 'Mathematics I', 'school': 'SMS'}
        self.assertIn('already here', self.request('post', 'courses/', data, self.user).json()['code'][0])

    def test_course_mistakes(self):
        for field, value in (('code', 'm101'), ('code', 'Maths'), ('code', 'M1'), ('school', 'XYZ'), ('name', '')):
            data = {'code': 'M102', 'name': 'Mathematics II', 'school': 'SMS', field: value}
            with self.subTest(data):
                self.assertIn(field, self.request('post', 'courses/', data, self.user).json())

    def test_cannot_approve_your_own_suggestion(self):
        data = {'code': 'M102', 'name': 'Mathematics II', 'school': 'SMS', 'appr': True}
        self.request('post', 'courses/', data, self.user)
        self.assertFalse(Course.objects.get(code='M102').appr)

    def test_semester_waits_for_approval(self):
        data = {'sem': 'SP', 'year': 2025, 'instructor': 'A Teacher'}
        self.assertEqual(self.request('post', 'courses/M101/semesters/', data).status_code, 401)
        self.assertEqual(self.request('post', 'courses/M101/semesters/', data, self.user).status_code, 204)
        itr = Itr.objects.get(sem='SP', year='2025')
        self.assertEqual((itr.appr, itr.op, itr.inst), (False, self.user, 'A Teacher'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.request('post', 'courses/M101/semesters/', data, self.user).status_code, 400)

    def test_semester_mistakes(self):
        for field, value in (('year', 1999), ('year', 3000), ('year', 'x'), ('sem', 'XX'), ('instructor', '')):
            data = {'sem': 'SP', 'year': 2025, 'instructor': 'A Teacher', field: value}
            with self.subTest(data):
                self.assertIn(field, self.request('post', 'courses/M101/semesters/', data, self.user).json())

    def test_mail_server_failure_does_not_lose_the_suggestion(self):
        data = {'code': 'M102', 'name': 'Mathematics II', 'school': 'SMS'}
        with patch('app.notify.mail_managers', side_effect=SMTPException), self.assertLogs('app.notify'):
            self.assertEqual(self.request('post', 'courses/', data, self.user).status_code, 204)
        self.assertTrue(Course.objects.filter(code='M102').exists())


class CommentTests(ArchiveTestCase):
    def setUp(self):
        super().setUp()
        self.path = f'semesters/{self.itr.pk}/comments/'

    def test_comment_and_delete(self):
        self.assertEqual(self.request('post', self.path, {'text': 'Hello'}).status_code, 401)
        self.assertEqual(self.request('post', self.path, {'text': ' '}, self.user).status_code, 400)
        comment = self.request('post', self.path, {'text': 'Hello'}, self.user).json()
        self.assertEqual((comment['author'], comment['mine']), ('A Student', True))

        [seen] = self.request('get', self.path).json()
        self.assertEqual((seen['text'], seen['mine']), ('Hello', False))
        self.assertNotIn('niser.ac.in', str(seen))

        path = f'comments/{comment["id"]}/'
        self.assertEqual(self.request('delete', path).status_code, 401)
        self.assertEqual(self.request('delete', path, user=self.other).status_code, 404)
        self.assertEqual(len(self.request('get', self.path).json()), 1)
        self.assertEqual(self.request('delete', path, user=self.user).status_code, 204)
        self.assertEqual(self.request('get', self.path).json(), [])


class ReportTests(ArchiveTestCase):
    def test_report_a_file(self):
        item = make_item(self.itr, op=self.other)
        path, data = f'files/{item.pk}/report/', {'reason': 'du', 'description': 'Same as Quiz 1'}
        self.assertEqual(self.request('post', path, data).status_code, 401)
        self.assertEqual(self.request('post', path, {'reason': 'zz'}, self.user).status_code, 400)
        self.assertEqual(self.request('post', path, data, self.user).status_code, 204)
        report = ItemReport.objects.get()
        self.assertEqual((report.item, report.user, report.typ, report.desc),
                         (item, self.user, 'du', 'Same as Quiz 1'))
        self.assertIn('Same as Quiz 1', mail.outbox[0].body)

    def test_report_a_comment(self):
        comment = Comment.objects.create(user=self.other, itr=self.itr, text='Rude')
        self.assertEqual(self.request('post', f'comments/{comment.pk}/report/', {'reason': 'ab'}, self.user).status_code, 204)
        self.assertEqual(CommentReport.objects.get().comment, comment)
        self.assertIn('Rude', mail.outbox[0].body)


class LeaderboardTests(ArchiveTestCase):
    def setUp(self):
        super().setUp()
        self.now = timezone.now()
        LeaderboardRound.objects.all().delete()
        self.first = LeaderboardRound.objects.create(name='First', start=self.now - timedelta(days=30))
        self.second = LeaderboardRound.objects.create(name='Second', start=self.now - timedelta(days=10))
        self.third = User.objects.create_user('c@niser.ac.in', name='C Student')

    def files(self, user, count, days_ago=1, **fields):
        for _ in range(count):
            make_item(self.itr, op=user, time=self.now - timedelta(days=days_ago), **fields)

    def board(self, user=None, **params):
        query = ''.join(f'?{key}={value}' for key, value in params.items())
        return self.request('get', f'leaderboard/{query}', user=user)

    def test_ranks_the_current_round_and_shares_ties(self):
        self.files(self.user, 2)
        self.files(self.other, 3)
        self.files(self.third, 2)
        data = self.board().json()
        self.assertEqual(data['round'], self.second.pk)
        self.assertEqual(data['leaders'], [
            {'rank': 1, 'name': 'B Student', 'uploads': 3},
            {'rank': 2, 'name': 'A Student', 'uploads': 2},
            {'rank': 2, 'name': 'C Student', 'uploads': 2},
        ])
        self.assertIsNone(data['you'])

    def test_a_round_counts_only_its_own_uploads(self):
        self.files(self.user, 1, days_ago=40)  # Before any round.
        self.files(self.user, 2, days_ago=20)  # In the first.
        self.files(self.other, 1, days_ago=5)  # In the second.
        self.assertEqual(self.board().json()['leaders'], [{'rank': 1, 'name': 'B Student', 'uploads': 1}])
        data = self.board(round=self.first.pk).json()
        self.assertEqual(data['leaders'], [{'rank': 1, 'name': 'A Student', 'uploads': 2}])
        self.assertEqual(data['rounds'], [
            {'id': self.second.pk, 'name': 'Second', 'start': self.second.start.isoformat().replace('+00:00', 'Z'), 'end': None},
            {'id': self.first.pk, 'name': 'First', 'start': self.first.start.isoformat().replace('+00:00', 'Z'),
             'end': self.second.start.isoformat().replace('+00:00', 'Z')},
        ])

    def test_anonymous_hidden_and_unowned_files_do_not_count(self):
        self.files(self.user, 1, anonymous=True)
        self.files(None, 1)
        make_item(make_itr(self.course, year='2025', appr=False), op=self.user, time=self.now)
        self.assertEqual(self.board().json()['leaders'], [])

    def test_says_where_you_are(self):
        self.files(self.other, 2)
        self.files(self.user, 1)
        self.assertEqual(self.board(self.user).json()['you'], {'rank': 2, 'uploads': 1})
        self.assertEqual(self.board(self.third).json()['you'], {'rank': None, 'uploads': 0})

    def test_shows_the_top_ten_and_ties_with_the_tenth(self):
        # Nine with 20 down to 12 uploads, three tied tenth with 11, and one with 1.
        for number in range(13):
            user = User.objects.create_user(f'u{number}@niser.ac.in', name=f'U{number:02}')
            self.files(user, 1 if number == 12 else 20 - min(number, 9))
        ranks = [row['rank'] for row in self.board().json()['leaders']]
        self.assertEqual(ranks, list(range(1, 10)) + [10, 10, 10])

    def test_a_new_round_starts_everyone_at_zero_and_keeps_the_files(self):
        self.files(self.user, 2)
        call_command('start_round', 'Third', stdout=StringIO())
        data = self.board().json()
        self.assertEqual((data['leaders'], [each['name'] for each in data['rounds']]), ([], ['Third', 'Second', 'First']))
        self.assertEqual(Item.objects.count(), 2)

    def test_rounds_yet_to_start_and_unknown_rounds(self):
        LeaderboardRound.objects.create(name='Later', start=self.now + timedelta(days=1))
        self.assertEqual(self.board().json()['round'], self.second.pk)
        self.assertEqual(self.board(round=999).status_code, 404)
        LeaderboardRound.objects.all().delete()
        self.assertEqual(self.board().json(), {'rounds': [], 'round': None, 'leaders': [], 'you': None})


class PopularTests(ArchiveTestCase):
    def setUp(self):
        super().setUp()
        self.b23, self.b24 = Batch.objects.create(name=23), Batch.objects.create(name=24)
        self.sms = self.course.school
        self.sps = School.objects.create(abbr='SPS', name='School of Physical Sciences', appr=True)
        self.set_profile(self.user, self.b23, self.sms)
        self.courses = {code: make_course(code, name=code) for code in ('M201', 'M202', 'P101', 'P102')}

    def set_profile(self, user, batch, school):
        profile = user.profile
        profile.batch, profile.school = batch, school
        profile.save()

    def opens(self, code, count, batch=None, school=None, weeks_ago=0):
        course = self.course if code == 'M101' else self.courses[code]
        week = monday(timezone.localdate()) - timedelta(weeks=weeks_ago)
        CourseOpens.objects.create(course=course, week=week, batch=batch, school=school, count=count)

    def popular(self, user=None):
        data = self.request('get', 'popular/', user=user).json()
        return data['label'], [each['code'] for each in data['courses']]

    def test_opening_a_file_counts_for_the_batch_and_school(self):
        item = make_item(self.itr)
        self.assertEqual(self.request('post', f'files/{item.pk}/opened/', user=self.user).status_code, 204)
        self.request('post', f'files/{item.pk}/opened/', user=self.user)
        self.request('post', f'files/{item.pk}/opened/')
        rows = CourseOpens.objects.order_by('-count').values_list('course__code', 'week', 'batch', 'school', 'count')
        week = monday(timezone.localdate())
        self.assertEqual(list(rows), [('M101', week, self.b23.pk, self.sms.pk, 2), ('M101', week, None, None, 1)])
        # Only counts: nothing links a row to a person.
        self.assertFalse(any(field.related_model is User for field in CourseOpens._meta.get_fields()))

    def test_hidden_files_and_too_many_opens(self):
        hidden = make_item(make_itr(self.course, year='2025', appr=False))
        self.assertEqual(self.request('post', f'files/{hidden.pk}/opened/').status_code, 404)
        item = make_item(self.itr)
        cache.clear()
        with patch('archive.views.OpenThrottle.rate', '2/hour'):
            statuses = [self.request('post', f'files/{item.pk}/opened/').status_code for _ in range(3)]
        self.assertEqual(statuses, [204, 204, 429])

    def test_batch_and_school_first_then_batch_then_everyone(self):
        self.opens('M201', 5, self.b23, self.sms)
        self.opens('M202', 9, self.b23, self.sps)
        self.opens('P101', 50, self.b24, self.sps)
        self.opens('P102', 1)
        with patch('archive.popular.SHOW', 3):
            self.assertEqual(self.popular(self.user), ('Popular with B23 · SMS', ['M201', 'M202', 'P101']))
        self.assertEqual(self.popular(self.user), ('Popular with B23 · SMS', ['M201', 'M202', 'P101', 'P102']))
        self.assertEqual(self.popular(), ('Popular in the archive', ['P101', 'M202', 'M201', 'P102']))

    def test_batch_alone_and_nothing_at_all(self):
        self.assertEqual(self.popular(self.user), ('', []))
        self.set_profile(self.user, self.b23, None)
        self.opens('M202', 2, self.b23, self.sps)
        self.opens('M201', 3, self.b23, self.sms)
        self.opens('M201', 4, self.b23, self.sps)
        self.assertEqual(self.popular(self.user), ('Popular with B23', ['M201', 'M202']))

    def test_only_the_last_eight_weeks_and_visible_courses(self):
        self.opens('M201', 5, weeks_ago=7)
        self.opens('M202', 50, weeks_ago=8)
        self.opens('P101', 50)
        Course.objects.filter(code='P101').update(appr=False)
        self.assertEqual(self.popular(), ('Popular in the archive', ['M201']))
