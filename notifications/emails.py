from django.conf import settings
from django.core.mail import send_mail
from .models import Notification, CustomerReminder
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.utils.translation import gettext_lazy as translate


def get_customer_reminder_recipients(*, customer, send_to_customer, contacts):
    recipients = []
    if send_to_customer:
        if not customer.email:
            raise ValidationError(translate('The customer has no email address.'))

        recipients.append(customer.email)

    recipients.extend(contact.email for contact in contacts)
    recipients = list(dict.fromkeys(email.strip().lower() for email in recipients))
    if not recipients:
        raise ValidationError(translate('Select at least one recipient.'))

    for email in recipients:
        validate_email(email)

    return recipients


def send_activity_assigned_email(notification: Notification) -> int:
    inspection = notification.inspection
    equipment = inspection.lab_stay.equipment
    subject = 'New activity assigned — Control Measurements'
    message = (
        'Hello,\n\n'
        'You have been assigned to a new laboratory activity.\n\n'
        f'Activity type: {inspection.get_inspection_type_display()}\n'
        f'Equipment type: {equipment.equipment_type.name}\n'
        f'Model: {equipment.model_name}\n'
        f'Serial number: {equipment.serial_number}\n\n'
        'Please log in to Control Measurements for more details.\n\n'
        'Best regards,\n'
        'Control Measurements'
    )

    return send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[notification.recipient.email],
        fail_silently=False,
    )


def build_customer_reminder_email(*, customer, equipment):
    subject = 'Upcoming and overdue equipment inspections'
    lines = [
        f'Dear {customer.company_name},',
        '',
        'Please find below the equipment that requires inspection:',
        '',
    ]

    current_site_id = None

    for item in equipment:
        if current_site_id != item.customer_site_id:
            current_site_id = item.customer_site_id
            lines.extend([
                f'{item.customer_site.name}:',
                '',
            ])

        lines.extend([
            f'Equipment: {item.equipment_type.name}',
            f'Model: {item.model_name or "—"}',
            f'Serial number: {item.serial_number}',
            f'Inventory number: {item.inventory_number or "—"}',
            f'Valid until: {item.current_valid_until:%d.%m.%Y}',
            '',
        ])

    lines.extend([
        'Please contact us to arrange the required inspections.',
        '',
        'Best regards,',
        'Control Measurements',
    ])

    return subject, '\n'.join(lines)


def send_customer_reminder_email(reminder: CustomerReminder) -> int:
    return send_mail(
        subject=reminder.subject,
        message=reminder.body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=reminder.recipients,
        fail_silently=False,
    )