import csv
import hashlib
import io
import tempfile
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase, override_settings

from app.models import Course, School

from .file_import import FileImporter
from .models import Item, Itr
from .recode import Recoder
from .tests import make_course, make_item, make_itr
from .uploads import MAX_BYTES

PDF = b'%PDF-1.7 a recovered paper'


def recode_row(old, new, name='', action='recode'):
    return {'old_code': old, 'new_code': new, 'new_name': name, 'action': action}


class RecodeTests(TestCase):
    def setUp(self):
        self.course = make_course('P303', name='Quantum Mechanics 2')

    def recode(self, *rows, **options):
        recoder = Recoder(list(rows), **options)
        recoder.run()
        return recoder

    def test_gives_the_new_code_and_keeps_the_old(self):
        recoder = self.recode(recode_row('p303', 'phy303', 'Quantum Mechanics II'))
        self.course.refresh_from_db()
        self.assertEqual((self.course.code, self.course.old_code, self.course.name),
                         ('PHY303', 'P303', 'Quantum Mechanics II'))
        self.assertEqual(recoder.counts['recoded'], 1)

    def test_running_again_changes_nothing(self):
        self.recode(recode_row('P303', 'PHY303'))
        again = self.recode(recode_row('P303', 'PHY303'))
        self.assertEqual((again.counts['already done'], again.notes), (1, []))

    def test_only_rows_marked_recode(self):
        self.recode(recode_row('P303', 'PHY303', action='keep'))
        self.course.refresh_from_db()
        self.assertEqual(self.course.code, 'P303')

    def test_never_merges_two_courses(self):
        make_course('H109', name='Technical Communication 1')
        make_course('H110', name='Technical Communication 2')
        recoder = self.recode(recode_row('H109', 'HS109'), recode_row('H110', 'HS109'))
        self.assertEqual(Course.objects.get(code='H110').old_code, '')
        self.assertIn('already has that code', recoder.notes[0])

    def test_mistakes(self):
        recoder = self.recode(recode_row('X999', 'XYZ999'), recode_row('P303', 'Physics'))
        self.assertEqual(recoder.counts['skipped'], 2)
        self.assertEqual(Course.objects.get().code, 'P303')

    def test_dry_run_changes_nothing(self):
        recoder = self.recode(recode_row('P303', 'PHY303'), dry_run=True)
        self.assertEqual(recoder.counts['recoded'], 1)
        self.assertEqual(Course.objects.get().code, 'P303')


class FileImportTests(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, media = Path(folder.name) / 'recovered', Path(folder.name) / 'media'
        self.root.mkdir()
        settings = override_settings(MEDIA_ROOT=media)
        settings.enable()
        self.addCleanup(settings.disable)
        School.objects.create(abbr='SPS', name='School of Physical Sciences')
        self.course = make_course('PHY304', name='Special Relativity', old_code='P304')

    def file(self, name, content=PDF):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return {'include': 'yes', 'source': name, 'sha256': hashlib.sha256(content).hexdigest(),
                'course': 'P304', 'name': 'Midsem', 'sem': 'SP', 'year': '2019', 'inst': '', 'note': ''}

    def run_import(self, *rows, **options):
        importer = FileImporter(list(rows), self.root, **options)
        importer.run()
        return importer

    def test_adds_a_file_under_a_renumbered_course(self):
        importer = self.run_import({**self.file('SPS/p304&p704_midsem_2019.pdf'), 'note': 'Also P704.'})
        item = Item.objects.get()
        self.assertEqual((item.itr.course, item.itr.sem, item.itr.year, item.itr.inst, item.itr.appr),
                         (self.course, 'SP', '2019', 'Unknown', True))
        self.assertEqual(item.desc, 'Also P704.\n\nImported from p304&p704_midsem_2019.pdf')
        self.assertEqual(Path(item.fl.path).read_bytes(), PDF)
        self.assertRegex(item.fl.name, r'^arc/files/[A-Za-z]+\.pdf$')
        self.assertEqual(importer.counts['added'], 1)

    def test_adds_a_course_that_is_not_here_yet(self):
        self.run_import({**self.file('cs201.pdf'), 'course': 'cse204', 'course_name': 'Theory of Computation',
                         'school': 'sps'})
        course = Course.objects.get(code='CSE204')
        self.assertEqual((course.name, course.school.abbr, course.appr), ('Theory of Computation', 'SPS', True))

    def test_finds_a_course_not_yet_renumbered_by_its_old_code(self):
        make_course('P303', name='Quantum Mechanics 2', school=self.course.school)
        self.run_import({**self.file('qm.pdf'), 'course': 'PHY303', 'old_course': 'P303',
                         'course_name': 'Quantum Mechanics II', 'school': 'SPS'})
        self.assertEqual(Item.objects.get().itr.course.code, 'P303')
        self.assertFalse(Course.objects.filter(code='PHY303').exists())

    def test_needs_a_name_and_school_for_a_new_course(self):
        importer = self.run_import({**self.file('cs201.pdf'), 'course': 'CSE204'})
        self.assertFalse(Item.objects.exists())
        self.assertIn('no course CSE204', importer.notes[0])

    def test_a_file_already_in_the_archive_is_not_added_again(self):
        row = self.file('copy.pdf')
        existing = make_item(make_itr(self.course), fl='arc/files/Old.pdf')
        Path(existing.fl.path).parent.mkdir(parents=True)
        Path(existing.fl.path).write_bytes(PDF)
        importer = self.run_import(row, {**self.file('again.pdf'), 'sha256': row['sha256']})
        self.assertEqual(importer.counts['already here'], 2)
        self.assertEqual(Item.objects.count(), 1)

    def test_running_again_adds_nothing(self):
        row = self.file('a.pdf')
        self.run_import(row)
        again = self.run_import(row)
        self.assertEqual((again.counts['added'], again.counts['already here']), (0, 1))
        self.assertEqual(Item.objects.count(), 1)

    def test_only_rows_marked_yes(self):
        self.run_import({**self.file('a.pdf'), 'include': 'check'}, {**self.file('b.pdf'), 'include': 'no'})
        self.assertFalse(Item.objects.exists())

    def test_refuses_files_the_archive_would_not_take(self):
        rows = [
            self.file('fake.pdf', b'<html>'),
            self.file('page.html', b'<html>'),
            {**self.file('changed.pdf'), 'sha256': '0' * 64},
            {**self.file('missing.pdf'), 'source': 'missing2.pdf'},
            {**self.file('escape.pdf'), 'source': '../media/escape.pdf'},
            {**self.file('when.pdf'), 'year': '19'},
            {**self.file('season.pdf'), 'sem': 'Odd'},
            {**self.file('unnamed.pdf'), 'name': ''},
        ]
        importer = self.run_import(*rows)
        self.assertEqual(importer.counts['skipped'], len(rows))
        self.assertFalse(Item.objects.exists())

    def test_large_files_only_when_asked(self):
        row = self.file('book.pdf', PDF + b' ' * MAX_BYTES)
        self.assertIn('limit', self.run_import(row).notes[0])
        self.assertEqual(self.run_import(row, allow_large=True).counts['added'], 1)

    def test_says_when_a_file_will_be_hidden(self):
        make_itr(self.course, sem='SP', year='2019', appr=False)
        importer = self.run_import(self.file('a.pdf'))
        self.assertIn('waiting for approval', importer.notes[0])

    def test_dry_run_changes_nothing(self):
        importer = self.run_import(self.file('a.pdf'), dry_run=True)
        self.assertEqual(importer.counts['added'], 1)
        self.assertFalse(Item.objects.exists() or Itr.objects.exists())
        self.assertFalse((Path(self.root.parent) / 'media').exists())

    def test_commands(self):
        sheet = self.root.parent / 'sheet.csv'
        row = self.file('a.pdf')
        with open(sheet, 'w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=list(row))
            writer.writeheader()
            writer.writerow(row)
        out = io.StringIO()
        call_command('import_files', sheet, self.root, '--dry-run', stdout=out)
        self.assertIn('Nothing has changed', out.getvalue())
        call_command('import_files', sheet, self.root, stdout=out)
        self.assertEqual(Item.objects.count(), 1)

        with open(sheet, 'w', newline='') as file:
            file.write('old_code,new_code,new_name,action\nM101,MAT101,Mathematics-I,recode\n')
        make_course('M101')
        call_command('recode_courses', sheet, stdout=out)
        self.assertEqual(Course.objects.get(old_code='M101').code, 'MAT101')
