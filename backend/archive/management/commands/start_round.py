from django.core.management.base import BaseCommand

from archive.models import LeaderboardRound


class Command(BaseCommand):
    help = (
        'Starts a new round of the archive leaderboard, now. Everyone starts again from zero; '
        'every file stays, and earlier rounds can still be viewed.'
    )

    def add_arguments(self, parser):
        parser.add_argument('name', help='what to call the round, such as "Spring 2027"')

    def handle(self, name, **options):
        LeaderboardRound.objects.create(name=name)
        self.stdout.write(f'Started the round "{name}".')
