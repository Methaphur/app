from pathlib import Path

import psycopg
from django.core.management.base import BaseCommand, CommandError
from psycopg.rows import dict_row

from archive.importer import Importer, read_arc


class Command(BaseCommand):
    help = (
        'Copies the old NISER Archive into this app. Give it a restored copy of the database, '
        'not the live one. Running it again adds only what is missing.'
    )

    def add_arguments(self, parser):
        parser.add_argument('database', help='postgres://user:password@host/name')
        parser.add_argument('media', type=Path, help="the folder of the old archive's uploads")
        parser.add_argument('--dry-run', action='store_true', help='show what would happen, and change nothing')

    def handle(self, database, media, dry_run, **options):
        if not media.is_dir():
            raise CommandError(f'{media} is not a folder.')
        try:
            with psycopg.connect(database, row_factory=dict_row) as connection:
                connection.read_only = True
                data = read_arc(connection)
        except psycopg.Error as error:
            raise CommandError(f'Could not read the old database: {error}')

        importer = Importer(data, media, dry_run)
        importer.run()

        self.stdout.write(f'{"":10}{"found":>8}{"added":>8}{"skipped":>9}{"already here":>14}')
        for kind in data:
            found, added, skipped = (c[kind] for c in (importer.found, importer.added, importer.skipped))
            self.stdout.write(f'{kind:10}{found:8}{added:8}{skipped:9}{found - added - skipped:14}')
        if importer.notes:
            self.stdout.write('\nCheck these:')
            for note in importer.notes:
                self.stdout.write(f'  - {note}')
        self.stdout.write('\nThat was a dry run. Nothing has changed.' if dry_run else '\nDone.')
