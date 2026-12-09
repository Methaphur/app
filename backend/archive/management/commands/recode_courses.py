from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from archive.recode import Recoder, read_sheet


class Command(BaseCommand):
    help = (
        'Gives courses their new NISER codes from a checked sheet (old_code, new_code, new_name, action). '
        'Each course keeps its old code too. Running it again changes nothing.'
    )

    def add_arguments(self, parser):
        parser.add_argument('sheet', type=Path, help='the CSV file')
        parser.add_argument('--dry-run', action='store_true', help='show what would happen, and change nothing')

    def handle(self, sheet, dry_run, **options):
        if not sheet.is_file():
            raise CommandError(f'{sheet} is not a file.')
        recoder = Recoder(read_sheet(sheet), dry_run)
        recoder.run()
        for outcome in ('recoded', 'already done', 'skipped'):
            self.stdout.write(f'{outcome:14}{recoder.counts[outcome]:5}')
        if recoder.notes:
            self.stdout.write('\nCheck these:')
            for note in recoder.notes:
                self.stdout.write(f'  - {note}')
        self.stdout.write('\nThat was a dry run. Nothing has changed.' if dry_run else '\nDone.')
