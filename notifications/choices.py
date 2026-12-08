from django.db import models
from django.utils.translation import gettext_lazy as translate


class NotificationType(models.TextChoices):
    ACTIVITY_ASSIGNED = 'activity_assigned', translate('New activity assigned')


class SystemEmailType(models.TextChoices):
    EMAIL_VERIFICATION = 'email_verification', translate('Email verification')
    REGISTRATION_REJECTED = 'registration_rejected', translate('Registration rejected')
    EMPLOYEE_REQUEST_APPROVED = 'employee_request_approved', translate('Employee request approved')
    EMPLOYEE_REQUEST_REJECTED = 'employee_request_rejected', translate('Employee request rejected')
    REGISTRATION_REQUESTED = 'registration_requested', translate('New registration request')
    EMPLOYEE_REQUEST_SUBMITTED = 'employee_request_submitted', translate('New employee request')


class EmailStatus(models.TextChoices):
    PENDING = 'pending', translate('Pending')
    SENT = 'sent', translate('Sent')
    FAILED = 'failed', translate('Failed')
    CANCELLED = 'cancelled', translate('Cancelled')