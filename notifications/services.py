from datetime import date
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as translate
from accounts.access import get_access_state
from customers.models import Customer, CustomerSite
from equipment.models import Equipment
from .models import CustomerReminder, CustomerReminderItem
from .selectors import get_reminder_equipment, get_reminder_contacts
from .emails import build_customer_reminder_email, get_customer_reminder_recipients


@transaction.atomic
def create_customer_reminder(
    *,
    customer_id: int,
    equipment_ids: list[int],
    send_to_customer: bool,
    recipient_contact_ids: list[int],
    end_date: date,
    actor,
    site_id: int | None = None,
) -> CustomerReminder:

    if not actor.is_authenticated or not actor.is_active or get_access_state(actor) != 'ready' or not actor.has_perm('notifications.add_customerreminder'):
        raise PermissionDenied

    try:
        customer = Customer.objects.get(pk=customer_id, is_active=True)
        site = CustomerSite.objects.get( pk=site_id, customer=customer, is_active=True) if site_id is not None else None

    except (Customer.DoesNotExist, CustomerSite.DoesNotExist) as exc:
        raise ValidationError(translate('The selected customer or site is not available.')) from exc

    equipment_ids = set(equipment_ids)
    contact_ids = set(recipient_contact_ids)

    if not equipment_ids:
        raise ValidationError(translate('Select at least one equipment item.'))

    list(Equipment.objects.filter(pk__in=equipment_ids).order_by('pk').select_for_update().values_list('pk', flat=True))
    equipment = list(get_reminder_equipment(customer=customer, site=site, end_date=end_date).filter(pk__in=equipment_ids))

    if len(equipment) != len(equipment_ids):
        raise ValidationError(translate('Some selected equipment is no longer available.'))

    contacts = list(get_reminder_contacts(customer=customer, site=site).filter(pk__in=contact_ids))

    if len(contacts) != len(contact_ids):
        raise ValidationError(translate('Some selected contacts are no longer available.'))

    recipients = get_customer_reminder_recipients(customer=customer, send_to_customer=send_to_customer, contacts=contacts)
    subject, body = build_customer_reminder_email(customer=customer, equipment=equipment)
    reminder = CustomerReminder.objects.create(
        customer=customer,
        site=site,
        created_by=actor,
        recipients=recipients,
        subject=subject,
        body=body,
        email_needs_dispatch=True,
    )
    CustomerReminderItem.objects.bulk_create([
        CustomerReminderItem(
            reminder=reminder,
            equipment=item,
            valid_until=item.current_valid_until,
        ) for item in equipment
    ])

    return reminder