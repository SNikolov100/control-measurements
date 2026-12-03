from django.db import models
from django.utils.translation import gettext_lazy as translate


class NotificationType(models.TextChoices):
    ACTIVITY_ASSIGNED = 'activity_assigned', translate('New activity assigned')