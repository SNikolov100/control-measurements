from datetime import date, datetime, timedelta
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as translate
from accounts.access import get_access_state
from customers.models import Customer, CustomerSite
from equipment.models import Equipment
from .models import CustomerReminder, CustomerReminderItem, DailyLaboratoryReport
from .selectors import get_reminder_equipment, get_reminder_contacts
from .emails import (build_customer_reminder_email, get_customer_reminder_recipients,
                     build_daily_lab_report_email, send_daily_lab_report_email)
from django.utils import timezone
from core.models import SystemSettings
import logging
from django.db.models import Q
from smtplib import SMTPException, SMTPResponseException, SMTPRecipientsRefused, SMTPServerDisconnected

logger = logging.getLogger(__name__)

@transaction.atomic
def create_customer_reminder(*, customer_id: int, equipment_ids: list[int], send_to_customer: bool, recipient_contact_ids: list[int],
                             end_date: date, actor,site_id: int | None = None,) -> CustomerReminder:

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


def create_daily_lab_report(*, recipient: str, due_days: int, generated_at: datetime | None = None) -> tuple[DailyLaboratoryReport, bool]:
    generated_at = timezone.now()
    report_date = timezone.localdate(generated_at)
    existing_report = DailyLaboratoryReport.objects.filter(report_date=report_date).first()

    if generated_at is None:
        generated_at = timezone.now()
    report_date = timezone.localdate(generated_at)

    if existing_report is not None:
        return existing_report, False

    subject, body = build_daily_lab_report_email(generated_at=generated_at, due_days=due_days)
    return DailyLaboratoryReport.objects.get_or_create(
        report_date=report_date,
        defaults={'generated_at': generated_at, 'recipient': recipient, 'subject': subject, 'body': body},
    )


def generate_scheduled_daily_lab_report() -> str:
    settings = SystemSettings.objects.first()

    if settings is None:
        return 'System settings not found'

    if not settings.daily_report_enabled:
        return 'Daily report disabled'

    if not settings.daily_report_email:
        return 'Daily report recipient not configured'

    generated_at = timezone.now()
    local_now = timezone.localtime(generated_at)

    if local_now.weekday() not in settings.daily_report_weekdays:
        return 'Not a reporting day'

    if local_now.time() < settings.daily_report_time:
        return 'Report time not reached'

    report, created = create_daily_lab_report(recipient=settings.daily_report_email, due_days=settings.daily_report_due_days, generated_at=generated_at)

    if not created:
        return 'Daily report already exists'

    return f'Daily report {report.pk} created'


def process_pending_daily_lab_reports() -> None:
    for _ in range(5):
        with transaction.atomic():
            report = (DailyLaboratoryReport.objects
                .filter(email_sent_at__isnull=True, email_failed_at__isnull=True)
                .filter(Q(next_attempt_at__isnull=True) | Q(next_attempt_at__lte=timezone.now()))
                .select_for_update(skip_locked=True)
                .order_by('report_date')
                .first()
            )

            if report is None:
                return

            try:
                sent_count = send_daily_lab_report_email(report)

            except (SMTPException, OSError, ValueError) as exc:
                temporary = False

                if isinstance(exc, SMTPResponseException):
                    temporary = 400 <= exc.smtp_code < 500

                elif isinstance(exc, SMTPRecipientsRefused):
                    temporary = bool(exc.recipients) and all(400 <= code < 500 for code, _ in exc.recipients.values())

                elif isinstance(exc, SMTPServerDisconnected):
                    temporary = True

                elif isinstance(exc, OSError):
                    temporary = not isinstance(exc, SMTPException)

                if temporary:
                    report.next_attempt_at = (timezone.now() + timedelta(minutes=5))
                    report.save(update_fields=['next_attempt_at'])
                    logger.warning('Temporary email error for daily report %s: %s', report.pk, type(exc).__name__,)
                    continue

                logger.error('Permanent email error for daily report %s: %s', report.pk, type(exc).__name__,)
                sent_count = 0

            report.next_attempt_at = None

            if sent_count == 1:
                report.email_sent_at = timezone.now()
            else:
                report.email_failed_at = timezone.now()

            report.save(update_fields=['next_attempt_at', 'email_sent_at', 'email_failed_at'])