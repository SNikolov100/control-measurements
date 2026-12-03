import os
from celery import Celery


os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Control_measurements.settings')

app = Celery('Control_measurements')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()