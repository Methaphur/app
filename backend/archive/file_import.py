"""
Adds files to the archive from a folder and a sheet that a person has checked.

Made for the files recovered after the old archive's disk failed, but it works
for any batch. The sheet is a CSV file with one row per file:

    include  yes, or anything else to leave the row out
    source   the file's path inside the folder
    sha256   its SHA-256, so that a file changed since the review isn't imported
    course   the course's code, new or old
    old_course   optional: the code the file's name gave, used if `course` isn't here yet, so that
             a file finds its course before the courses are renumbered too
    course_name, school   only needed if neither course is here yet
    name     what to call the file, such as "Midsem" or "Quiz 2"
    sem      FA, SP, SU or WI
    year     such as 2019, or 0000 if nobody knows
    inst     the instructor, if known
    note     shown under the file, such as "Also PHY704."

A file that is already in the archive, byte for byte, is never added again. So
running it twice, or on another copy of the archive, adds only what is missing.
"""

import hashlib
import os
import re
import shutil
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from app.models import Course, School

from .models import SEMS, Item, Itr, gen_file_name
from .recode import CODE, DryRun, read_sheet
from .uploads import ALLOWED, MAX_BYTES, SIGNATURES, extension

FIRST_YEAR = 2007


def sha256(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as file:
        for block in iter(lambda: file.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def description(row, source):
    imported = f'Imported from {Path(source).name}'
    return f'{row["note"]}\n\n{imported}' if row.get('note') else imported


class FileImporter:
    def __init__(self, rows, root, dry_run=False, allow_large=False):
        self.rows = [row for row in rows if row.get('include', '').lower() == 'yes']
        self.root = Path(root).resolve()
        self.dry_run = dry_run
        self.allow_large = allow_large
        self.counts = Counter()
        self.notes = []

    def run(self):
        self.here = self.hashes_here()
        try:
            with transaction.atomic():
                for row in self.rows:
                    self.counts[self.add(row)] += 1
                if self.dry_run:
                    raise DryRun
        except DryRun:
            pass

    def hashes_here(self):
        found = set()
        for name in Item.objects.values_list('fl', flat=True):
            path = Path(settings.MEDIA_ROOT) / name
            if path.is_file():
                found.add(sha256(path))
        return found

    def add(self, row):
        source = row.get('source', '')
        where = source or '(a row with no source)'
        path = (self.root / source).resolve()
        if not source or not path.is_relative_to(self.root) or not path.is_file():
            self.notes.append(f'{where}: no such file.')
            return 'skipped'
        problem = self.check_file(path, row) or self.check_details(row)
        if problem:
            self.notes.append(f'{where}: {problem}')
            return 'skipped'
        digest = row['sha256'].lower()
        if digest in self.here:
            return 'already here'

        course = self.course(row)
        if course is None:
            self.notes.append(
                f'{where}: there is no course {row["course"].upper()}, '
                'and no course_name and school to add it with.'
            )
            return 'skipped'
        itr, _ = Itr.objects.get_or_create(
            course=course, sem=row['sem'].upper(), year=row['year'],
            defaults={'inst': row.get('inst') or 'Unknown', 'appr': True},
        )
        if not (course.appr and itr.appr):
            self.notes.append(f'{where}: {itr} is waiting for approval, so the file is hidden until it is approved.')

        item = Item(itr=itr, name=row['name'], desc=description(row, source), appr=True, time=timezone.now())
        item.fl.name = gen_file_name(item, path.name)
        self.copy(path, item.fl.name)
        item.save()
        self.here.add(digest)
        return 'added'

    def check_file(self, path, row):
        ext = extension(path.name)
        if ext not in ALLOWED:
            return f'the archive does not take {ext or "files without an extension"}.'
        if path.stat().st_size > MAX_BYTES and not self.allow_large:
            return f'over the {MAX_BYTES // 1024 // 1024} MB limit for uploads. Use --allow-large to add it anyway.'
        with open(path, 'rb') as file:
            head = file.read(1024)
        if ext in SIGNATURES and not SIGNATURES[ext](head):
            return f"it isn't really a {ext[1:].upper()}."
        if sha256(path) != row.get('sha256', '').lower():
            return 'it has changed since the sheet was made.'
        return None

    def check_details(self, row):
        if not CODE.match(row.get('course', '')):
            return 'the course code looks wrong.'
        if row.get('sem', '').upper() not in dict(SEMS):
            return 'sem must be FA, SP, SU or WI.'
        year = row.get('year', '')
        if year != '0000' and not (re.fullmatch(r'\d{4}', year) and FIRST_YEAR <= int(year) <= timezone.localdate().year):
            return 'year must be a year since 2007, or 0000.'
        if not 0 < len(row.get('name', '')) <= Item._meta.get_field('name').max_length:
            return 'the name must be between 1 and 64 characters.'
        return None

    def course(self, row):
        course = Course.find(Course.objects, row['course']) or Course.find(Course.objects, row.get('old_course', ''))
        if course:
            return course
        school = School.objects.filter(abbr__iexact=row.get('school', '')).first()
        if not (school and row.get('course_name')):
            return None
        # A person checked the sheet, so the course needs no further approval.
        return Course.objects.create(code=row['course'].upper(), name=row['course_name'], school=school, appr=True)

    def copy(self, source, name):
        if self.dry_run:
            return
        target = Path(settings.MEDIA_ROOT) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        # Under another name until it's complete, in case this is interrupted.
        partial = target.with_name(f'{target.name}.partial')
        shutil.copyfile(source, partial)
        os.replace(partial, target)
