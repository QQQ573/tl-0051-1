import time
from django.core.management.base import BaseCommand
from django.db import connections
from django.db.utils import OperationalError


class Command(BaseCommand):
    help = 'Wait for database to become available'

    def handle(self, *args, **options):
        self.stdout.write('Waiting for database...')
        db_conn = None
        attempts = 0
        max_attempts = 30
        while db_conn is None and attempts < max_attempts:
            try:
                db_conn = connections['default']
                db_conn.cursor()
            except OperationalError:
                attempts += 1
                self.stdout.write(f'Database unavailable, waiting 2s... (attempt {attempts}/{max_attempts})')
                time.sleep(2)
        if db_conn is None:
            self.stderr.write('Could not connect to database after multiple attempts')
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS('Database is available!'))
