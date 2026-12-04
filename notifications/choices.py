from django.db import models
from django.utils.translation import gettext_lazy as translate


class NotificationType(models.TextChoices):
    ACTIVITY_ASSIGNED = 'activity_assigned', translate('New activity assigned')


class CustomerReminderStatus(models.TextChoices):
    PENDING = 'pending', translate('Pending')
    AWAITING_RESULT = 'awaiting_result', translate('Awaiting result')
    SENT = 'sent', translate('Sent')
    FAILED = 'failed', translate('Failed')