"""
Copies the old NISER Archive (github.com/sdgniser/arc) into this app.

Rows are matched by what identifies them in real life, such as an email address
or a course code, rather than by ID. So it can run again after people have
started using this app: it adds what's missing and changes nothing else.
"""

import os
import re
import shutil
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.db import transaction

from app.models import Batch, Course, School, User, UserManager

from .models import Comment, Item, Itr
from .uploads import ALLOWED, extension

QUERIES = {
    'users': 'SELECT id, email, name, password, is_active, is_staff, last_login, date_joined FROM authtools_user',
    'profiles': 'SELECT user_id, school_id, batch, prog, about FROM main_profile',
    'schools': 'SELECT id, abbr, name, appr FROM main_school',
    'courses': 'SELECT id, code, name, school_id, op_id, appr FROM main_course',
    'itrs': 'SELECT id, course_id, sem, year, inst, op_id, appr FROM main_itr',
    'items': 'SELECT id, itr_id, op_id, name, "desc", fl, appr, time FROM main_item',
    'comments': 'SELECT id, itr_id, user_id, text, posted, vis FROM main_comment',
}


def read_arc(connection):
    """Everything to import, as lists of dicts. The connection must return dicts."""
    return {
        name: connection.execute(f'{query} ORDER BY 1').fetchall()
        for name, query in QUERIES.items()
    }


class DryRun(Exception):
    pass


class Importer:
    def __init__(self, data, media, dry_run=False):
        self.data = data
        self.media = Path(media)
        self.dry_run = dry_run
        self.found = Counter()
        self.added = Counter()
        self.skipped = Counter()
        self.notes = []

    def run(self):
        # All or nothing. Copied files may be left behind, which does no harm.
        try:
            with transaction.atomic():
                self.users = self.import_each('users', self.import_user)
                self.schools = self.import_each('schools', self.import_school)
                self.import_each('profiles', self.import_profile)
                self.courses = self.import_each('courses', self.import_course)
                self.itrs = self.import_each('itrs', self.import_itr)
                self.import_each('items', self.import_item)
                self.import_each('comments', self.import_comment)
                if self.dry_run:
                    raise DryRun
        except DryRun:
            pass

    def import_each(self, kind, import_one):
        """Returns what each old ID became."""
        new = {}
        for row in self.data[kind]:
            self.found[kind] += 1
            obj, added = import_one(row)
            if obj is None:
                self.skipped[kind] += 1
                continue
            self.added[kind] += added
            new[row.get('id')] = obj
        return new

    def import_user(self, row):
        contributors = {
            *(r['op_id'] for kind in ('courses', 'itrs', 'items') for r in self.data[kind]),
            *(r['user_id'] for r in self.data['comments']),
        }
        if not row['is_active'] and row['last_login'] is None and row['id'] not in contributors:
            # They never confirmed their address, so leave it free to sign up with.
            return None, False

        email = UserManager.normalize_email(row['email'])
        user = User.objects.filter(email=email).first()
        if user:
            return user, False
        # Nobody becomes an admin here without someone deciding so.
        if row['is_staff']:
            self.notes.append(f'{email} was an admin. They are an ordinary user here.')
        if not email.endswith(f'@{settings.SIGNUP_EMAIL_DOMAIN}'):
            self.notes.append(f'{email} is not a @{settings.SIGNUP_EMAIL_DOMAIN} address.')
        user = User(
            email=email, name=row['name'], password=row['password'], is_active=row['is_active'],
            last_login=row['last_login'], date_joined=row['date_joined'],
        )
        user.save()
        user.is_new = True
        return user, True

    def import_school(self, row):
        school = School.objects.filter(abbr__iexact=row['abbr']).first()
        if school:
            return school, False
        return School.objects.create(abbr=row['abbr'], name=row['name'], appr=row['appr']), True

    def import_profile(self, row):
        user = self.users.get(row['user_id'])
        if user is None:
            return None, False
        if not getattr(user, 'is_new', False):
            return user.profile, False
        profile = user.profile
        profile.school = self.schools.get(row['school_id'])
        profile.about = row['about']
        profile.joined = user.date_joined
        # People typed these in freely: 2024 or 24, and "Int MSc" in every way possible.
        if row['batch']:
            profile.batch, _ = Batch.objects.get_or_create(name=row['batch'] % 100)
        if re.match(r'int|bs-ms', row['prog'], re.IGNORECASE):
            profile.prog = 'Int. M.Sc'
        profile.save()
        return profile, True

    def import_course(self, row):
        # Matches a course that has since been given a new code, too.
        course = Course.find(Course.objects, row['code'])
        if course:
            return course, False
        owner = self.users.get(row['op_id'])
        return Course.objects.create(
            code=row['code'].upper(), name=row['name'], school=self.schools[row['school_id']],
            op=owner and owner.profile, appr=row['appr'],
        ), True

    def import_itr(self, row):
        return Itr.objects.get_or_create(
            course=self.courses[row['course_id']], sem=row['sem'], year=row['year'],
            defaults={'inst': row['inst'], 'op': self.users.get(row['op_id']), 'appr': row['appr']},
        )

    def import_item(self, row):
        source = self.media / row['fl']
        where = f'"{row["name"]}" in {self.itrs[row["itr_id"]]} ({row["fl"]})'
        if source.name != row['fl'] or extension(row['fl']) not in ALLOWED:
            self.notes.append(f'{where} has a file name we do not accept.')
            return None, False
        if not source.is_file():
            self.notes.append(f'{where} has no file.')
            return None, False

        name = f'arc/files/{row["fl"]}'
        added = not Item.objects.filter(fl=name).exists()
        if not self.copy(source, name):
            self.notes.append(f'{where} clashes with a different file of the same name here.')
            return None, False
        if not added:
            return Item.objects.get(fl=name), False
        return Item.objects.create(
            itr=self.itrs[row['itr_id']], op=self.users.get(row['op_id']), fl=name,
            name=row['name'], desc=row['desc'], appr=row['appr'], time=row['time'],
        ), True

    def copy(self, source, name):
        """Whether the file is in place. Never overwrites a different one."""
        target = Path(settings.MEDIA_ROOT) / name
        if target.exists():
            return target.stat().st_size == source.stat().st_size
        if not self.dry_run:
            target.parent.mkdir(parents=True, exist_ok=True)
            # Under another name until it's complete, in case this is interrupted.
            partial = target.with_name(f'{target.name}.partial')
            shutil.copyfile(source, partial)
            os.replace(partial, target)
        return True

    def import_comment(self, row):
        user = self.users.get(row['user_id'])
        return Comment.objects.get_or_create(
            user=user, itr=self.itrs[row['itr_id']], posted=row['posted'],
            defaults={'text': row['text'], 'vis': row['vis']},
        )
