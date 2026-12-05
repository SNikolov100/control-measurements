from django.db import models
from django.utils.translation import gettext_lazy as translate


class Weekday(models.IntegerChoices):
    MONDAY = 0, translate('Monday')
    TUESDAY = 1, translate('Tuesday')
    WEDNESDAY = 2, translate('Wednesday')
    THURSDAY = 3, translate('Thursday')
    FRIDAY = 4, translate('Friday')
    SATURDAY = 5, translate('Saturday')
    SUNDAY = 6, translate('Sunday')

class CalendarPeriod(models.IntegerChoices):
    ONE_WEEK = 7, translate('1 week')
    TWO_WEEKS = 14, translate('2 weeks')
    ONE_MONTH = 30, translate('1 month')