from celery import shared_task
from django.utils import timezone
from accounts.access import get_access_state
from inspections.models import Inspection
from .choices import NotificationType
from .emails import send_activity_assigned_email, send_customer_reminder_email
from .models import Notification, CustomerReminder
from datetime import datetime
from django.db import transaction
from smtplib import SMTPRecipientsRefused, SMTPResponseException, SMTPException
from .selectors import get_reminder_contacts
from .services import generate_scheduled_daily_lab_report, process_pending_daily_lab_reports

class TemporaryEmailError(Exception):
    ...

@shared_task(autoretry_for=(TemporaryEmailError,), max_retries=3, retry_backoff=30, retry_backoff_max=300, retry_jitter=True)
@transaction.atomic
def send_notification_email(notification_id: int) -> str:
    notification = (Notification.objects
        .select_for_update(of=('self',))
        .select_related('recipient__person', 'recipient__employee', 'inspection__lab_stay__equipment__equipment_type')
        .filter(pk=notification_id)
        .first()
    )

    if notification is None:
        return 'Notification not found'

    stored_email_sent_at: datetime | None = notification.email_sent_at

    if stored_email_sent_at is not None:
        return 'Email already sent'

    if notification.notification_type != NotificationType.ACTIVITY_ASSIGNED:
        return 'Unsupported notification type'

    recipient = notification.recipient
    inspection = notification.inspection

    if not recipient.is_active or not recipient.email_verified or get_access_state(recipient) != 'ready':
        return 'Recipient is not eligible'

    if inspection.status in (Inspection.Status.COMPLETED, Inspection.Status.CANCELLED):
        return 'Activity is already closed'

    if not inspection.assigned_employees.filter(user_id=recipient.pk, is_active=True).exists():
        return 'Employee is no longer assigned'

    try:
        sent_count = send_activity_assigned_email(notification)

    except SMTPResponseException as exc:
        if 400 <= exc.smtp_code < 500:
            raise TemporaryEmailError(f'Temporary SMTP error: {exc.smtp_code}') from exc
        raise

    except SMTPRecipientsRefused as exc:
        if exc.recipients and all(400 <= code < 500 for code, _ in exc.recipients.values()):
            raise TemporaryEmailError('Recipient temporarily refused') from exc
        raise

    if sent_count != 1:
        raise RuntimeError('Notification email was not sent')

    notification.email_sent_at = timezone.now()
    notification.save(update_fields=['email_sent_at'])

    return 'Email sent successfully'


@shared_task(ignore_result=True, store_errors_even_if_ignored=True)
def dispatch_pending_notification_emails() -> None:
    for _ in range(50):
        with transaction.atomic():
            notification = (Notification.objects
                .filter(email_needs_dispatch=True, email_sent_at__isnull=True)
                .select_for_update(skip_locked=True)
                .order_by('pk')
                .first()
            )

            if notification is None:
                return

            send_notification_email.apply_async(args=(notification.pk,))
            notification.email_needs_dispatch = False
            notification.save(update_fields=['email_needs_dispatch'])


@shared_task(bind=True, max_retries=3)
@transaction.atomic
def send_customer_reminder_email_task(self, reminder_id: int) -> str:
    reminder = CustomerReminder.objects.select_for_update(of=('self',)).select_related('customer', 'site').filter(pk=reminder_id).first()

    if reminder is None:
        return 'Reminder not found'

    stored_email_sent_at: datetime | None = reminder.email_sent_at
    stored_email_failed_at: datetime | None = reminder.email_failed_at

    if stored_email_sent_at is not None:
        return 'Email already sent'

    if stored_email_failed_at is not None:
        return 'Reminder already failed'

    customer = reminder.customer
    site = reminder.site
    allowed_recipients = set(get_reminder_contacts(customer=customer, site=site).values_list('email', flat=True))

    if customer.email:
        allowed_recipients.add(customer.email)

    allowed_recipients = {email.strip().lower() for email in allowed_recipients}
    scope = {'equipment__customer_site__customer_id': customer.pk}

    if site is not None:
        scope['equipment__customer_site_id'] = site.pk

    if (
        not customer.is_active
        or (site is not None and (not site.is_active or site.customer_id != customer.pk))
        or reminder.items.exclude(**scope).exists()
        or not reminder.recipients
        or not set(reminder.recipients).issubset(allowed_recipients)
    ):
        reminder.email_needs_dispatch = False
        reminder.email_failed_at = timezone.now()
        reminder.save(update_fields=['email_needs_dispatch', 'email_failed_at'])
        return 'Reminder scope is no longer valid'

    try:
        sent_count = send_customer_reminder_email(reminder)

    except (SMTPException, OSError, ValueError) as exc:
        temporary = False

        if isinstance(exc, SMTPResponseException):
            temporary = 400 <= exc.smtp_code < 500

        elif isinstance(exc, SMTPRecipientsRefused):
            temporary = bool(exc.recipients) and all(400 <= code < 500 for code, _ in exc.recipients.values())

        if temporary and self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=30 * 2 ** self.request.retries)

        sent_count = 0

    reminder.email_needs_dispatch = False

    if sent_count == 1:
        reminder.email_sent_at = timezone.now()
        result = 'Email sent successfully'
    else:
        reminder.email_failed_at = timezone.now()
        result = 'Email sending failed'

    reminder.save(update_fields=['email_needs_dispatch', 'email_sent_at', 'email_failed_at'])
    return result


@shared_task(ignore_result=True, store_errors_even_if_ignored=True)
def dispatch_pending_customer_reminders() -> None:
    for _ in range(50):
        with transaction.atomic():
            reminder = (CustomerReminder.objects
                .filter(email_needs_dispatch=True, email_sent_at__isnull=True, email_failed_at__isnull=True)
                .select_for_update(skip_locked=True)
                .order_by('pk')
                .first()
            )

            if reminder is None:
                return

            send_customer_reminder_email_task.apply_async(args=(reminder.pk,))
            reminder.email_needs_dispatch = False
            reminder.save(update_fields=['email_needs_dispatch'])


@shared_task(ignore_result=True, store_errors_even_if_ignored=True)
def process_daily_lab_reports() -> None:
    generate_scheduled_daily_lab_report()
    process_pending_daily_lab_reports()