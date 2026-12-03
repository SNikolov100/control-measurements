from django.conf import settings
from django.core.mail import send_mail
from .models import Notification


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