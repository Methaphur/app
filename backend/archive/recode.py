"""
Gives courses the codes NISER uses from the 2024 batch on, from a sheet that a
person has checked. Each course keeps its old code, so it can still be found by it.

The sheet is a CSV file with the columns old_code, new_code, new_name and action.
Only rows whose action is "recode" are used. Running it again changes nothing.
"""

import csv
import re
from collections import Counter

from django.db import transaction

from app.models import Course

CODE = re.compile(r'^[A-Za-z]{1,3}\d{3}$')


class DryRun(Exception):
    pass


def read_sheet(path):
    with open(path, newline='', encoding='utf-8-sig') as sheet:
        return [{key.strip(): (value or '').strip() for key, value in row.items() if key} for row in csv.DictReader(sheet)]


class Recoder:
    def __init__(self, rows, dry_run=False):
        self.rows = [row for row in rows if row.get('action', '').lower() == 'recode']
        self.dry_run = dry_run
        self.counts = Counter()
        self.notes = []

    def run(self):
        try:
            with transaction.atomic():
                for row in self.rows:
                    self.counts[self.recode(row)] += 1
                if self.dry_run:
                    raise DryRun
        except DryRun:
            pass

    def recode(self, row):
        old, new, name = row.get('old_code', '').upper(), row.get('new_code', '').upper(), row.get('new_name', '')
        if not CODE.match(old) or not CODE.match(new):
            self.notes.append(f'{old or "?"} → {new or "?"}: a code looks like M101 or PHY303.')
            return 'skipped'
        course = Course.objects.filter(code__iexact=new, old_code__iexact=old).first()
        if course:
            return 'already done'
        course = Course.objects.filter(code__iexact=old).first()
        if course is None:
            self.notes.append(f'{old} → {new}: there is no course {old}.')
            return 'skipped'
        if course.old_code:
            self.notes.append(f'{old} → {new}: {old} already used to be {course.old_code}.')
            return 'skipped'
        taken = Course.find(Course.objects.exclude(pk=course.pk), new)
        if taken:
            # Merging two courses would mix their semesters and break links to one of them.
            self.notes.append(f'{old} → {new}: {taken.code} {taken.name} already has that code. Not merged.')
            return 'skipped'
        course.old_code, course.code = course.code, new
        if name:
            course.name = name
        course.save(update_fields=['code', 'old_code', 'name'])
        return 'recoded'
