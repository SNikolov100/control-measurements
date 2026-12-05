from django.db import models
from django.utils.translation import gettext_lazy as translate


class RegistrationStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    APPROVED = 'approved', 'Approved'
    REJECTED = 'rejected', 'Rejected'


class RegistrationAction(models.TextChoices):
    APPROVE = 'approve', translate('Approve')
    REJECT = 'reject', translate('Reject')
    RECONSIDER = 'reconsider', translate('Reconsider')


class UserRole(models.TextChoices):
    EMPLOYEE = 'Employee', translate('Employee')
    OPERATOR = 'Operator', translate('Operator')