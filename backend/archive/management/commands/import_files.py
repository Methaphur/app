from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from archive.file_import import FileImporter
from archive.recode import read_sheet


class Command(BaseCommand):
    help = (
        'Adds files to the archive from a folder and a checked sheet, one row per file. '
        'Files already in the archive, byte for byte, are never added again.'
    )

    def add_arguments(self, parser):
        parser.add_argument('sheet', type=Path, help='the CSV file')
        parser.add_argument('folder', type=Path, help="the folder the sheet's paths start from")
        parser.add_argument('--dry-run', action='store_true', help='show what would happen, and change nothing')
        parser.add_argument('--allow-large', action='store_true', help='also add files over the upload limit')

    def handle(self, sheet, folder, dry_run, allow_large, **options):
        if not sheet.is_file():
            raise CommandError(f'{sheet} is not a file.')
        if not folder.is_dir():
            raise CommandError(f'{folder} is not a folder.')
        importer = FileImporter(read_sheet(sheet), folder, dry_run, allow_large)
        importer.run()
        self.stdout.write(f'{len(importer.rows)} rows to include.')
        for outcome in ('added', 'already here', 'skipped'):
            self.stdout.write(f'{outcome:14}{importer.counts[outcome]:5}')
        if importer.notes:
            self.stdout.write('\nCheck these:')
            for note in importer.notes:
                self.stdout.write(f'  - {note}')
        self.stdout.write('\nThat was a dry run. Nothing has changed.' if dry_run else '\nDone.')
