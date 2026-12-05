from django.db import models
from django.utils.translation import gettext_lazy as translate


class IntervalUnit(models.TextChoices):
    DAYS = 'days', translate('Days')
    MONTHS = 'months', translate('Months')
    YEARS = 'years', translate('Years')


class EquipmentStatus(models.TextChoices):
    IN_SERVICE = 'in_service', translate('In service')
    WAITING_INSPECTION = 'waiting_inspection', translate('Waiting for inspection')
    UNDER_INSPECTION = 'under_inspection', translate('Under inspection')
    UNDER_REPAIR = 'under_repair', translate('Under repair')
    WAITING_REINSPECTION = 'waiting_reinspection', translate('Waiting for reinspection')
    TEMPORARILY_SUSPENDED = 'temporarily_suspended', translate('Temporarily suspended')
    DECOMMISSIONED = 'decommissioned', translate('Decommissioned')