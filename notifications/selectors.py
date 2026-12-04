from customers.models import CustomerContact
from equipment.selectors import get_due_equipment
from django.db.models import Case, When, Value, CharField
from .models import CustomerReminder
from .choices import CustomerReminderStatus

def get_reminder_equipment(*, customer, end_date, site=None):
    queryset = get_due_equipment(end_date).filter(
        customer_site__customer=customer,
        customer_site__customer__is_active=True,
        customer_site__is_active=True,
    )

    if site is not None:
        queryset = queryset.filter(customer_site=site)

    return queryset


def get_reminder_contacts(*, customer, site=None):
    if site is None:
        return CustomerContact.objects.none()

    return (CustomerContact.objects
        .filter(site=site, site__customer=customer, site__is_active=True, site__customer__is_active=True, is_active=True)
        .exclude(email='')
        .select_related('site', 'site__customer')
    )


def get_customer_reminders():
    return (CustomerReminder.objects
        .select_related('customer', 'site', 'created_by')
        .annotate(delivery_status=Case(
            When(email_sent_at__isnull=False, then=Value(CustomerReminderStatus.SENT)),
            When(email_failed_at__isnull=False, then=Value(CustomerReminderStatus.FAILED)),
            When(email_needs_dispatch=True, then=Value(CustomerReminderStatus.PENDING)),
            default=Value(CustomerReminderStatus.AWAITING_RESULT),
            output_field=CharField(),
            ),
        )
    )