from django.conf import settings
from django.test import TestCase, override_settings


@override_settings(
    MAINTENANCE_MODE=False,
    STORAGES={**settings.STORAGES, 'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}})
class BaseTestCase(TestCase):
    ...