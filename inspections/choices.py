from django.db import models
from django.utils.translation import gettext_lazy as translate


class InspectionType(models.TextChoices):
    PERIODIC = 'periodic', translate('Periodic inspection')
    EXTRAORDINARY = 'extraordinary', translate('Extraordinary inspection')
    REPAIR = 'repair', translate('Repair')
    REINSPECTION = 'reinspection', translate('Reinspection after repair')


class InspectionStatus(models.TextChoices):
    PENDING = 'pending', translate('Pending')
    IN_PROGRESS = 'in_progress', translate('In progress')
    INTERRUPTED = 'interrupted', translate('Interrupted')
    COMPLETED = 'completed', translate('Completed')
    CANCELLED = 'cancelled', translate('Cancelled')


class InspectionResult(models.TextChoices):
    PASSED = 'passed', translate('Passed')
    FAILED = 'failed', translate('Failed')


class InspectionHistoryEventType(models.TextChoices):
    REGISTERED = 'registered', translate('Registered')
    ASSIGNED = 'assigned', translate('Assigned')
    STARTED = 'started', translate('Started')
    INTERRUPTED = 'interrupted', translate('Interrupted')
    RESUMED = 'resumed', translate('Resumed')
    COMPLETED = 'completed', translate('Completed')
    CANCELLED = 'cancelled', translate('Cancelled')