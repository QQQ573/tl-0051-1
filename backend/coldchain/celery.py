import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'coldchain.settings')

app = Celery('coldchain')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

app.conf.beat_schedule = {
    'check-gps-stale-every-hour': {
        'task': 'gps_tracking.tasks.check_gps_stale_orders',
        'schedule': crontab(minute=0),
    },
}
