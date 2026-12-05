from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as translate
from django.utils import timezone


def validate_username_no_at(value):
    if '@' in value:
        raise ValidationError(
            translate("Username cannot contain '@'."),
            code='invalid_username',
        )

def validate_date_of_birth(value):
    today = timezone.localdate()

    if value > today:
        raise ValidationError(translate('Date of birth cannot be in the future.'), code='future_date_of_birth')

    age = today.year - value.year

    if (today.month, today.day) < (value.month, value.day):
        age -= 1

    if age < 16:
        raise ValidationError(translate('The minimum age is 16 years.'), code='minimum_age')