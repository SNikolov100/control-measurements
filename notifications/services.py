from datetime import date, datetime, timedelta
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as translate
from accounts.access import get_access_state
from customers.models import Customer, CustomerSite
from equipment.models import Equipment
from .models import CustomerReminder, CustomerReminderItem, DailyLaboratoryReport, SystemEmail, Notification
from .selectors import get_reminder_equipment, get_reminder_contacts
from .emails import (build_customer_reminder_email, get_customer_reminder_recipients, send_customer_reminder_email,
                     build_daily_lab_report_email, send_daily_lab_report_email, send_activity_assigned_email)
from django.utils import timezone
from core.models import SystemSettings
import logging
from django.db.models import Q
from smtplib import SMTPException
from accounts.models import AppUser
from accounts.emails import send_queued_verification_email, send_registration_rejected_email, send_registration_requested_email
from .utils import is_temporary_email_error
from employees.models import EmployeeRequest
from employees.emails import send_employee_request_result_email, send_employee_request_submitted_email
from .choices import NotificationType, EmailStatus
from inspections.models import Inspection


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
        email_status=EmailStatus.PENDING,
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

    if generated_at is None:
        generated_at = timezone.now()

    report_date = timezone.localdate(generated_at)
    existing_report = DailyLaboratoryReport.objects.filter(report_date=report_date).first()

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
                if is_temporary_email_error(exc):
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



ADMIN_NOTIFICATION_TYPES = (SystemEmail.Type.REGISTRATION_REQUESTED, SystemEmail.Type.EMPLOYEE_REQUEST_SUBMITTED)
def get_system_email_recipient(user: AppUser, email_type: str) -> str | None:

    if email_type in ADMIN_NOTIFICATION_TYPES:
        settings = SystemSettings.objects.first()

        if settings and settings.admin_notifications_enabled:
            return settings.admin_notification_email or None

        return None
    return user.email


@transaction.atomic
def queue_system_email(user: AppUser, email_type: str) -> bool:
    user_queryset = AppUser.objects.filter(pk=user.pk, email=user.email)
    if email_type not in ADMIN_NOTIFICATION_TYPES:
        user_queryset = user_queryset.select_for_update(skip_locked=True)

    current_user = user_queryset.first()

    if current_user is None:
        return False

    if not is_system_email_eligible(current_user, email_type):
        return False

    if email_type == SystemEmail.Type.EMAIL_VERIFICATION:
        last_sent = current_user.email_verification_sent_at

        if last_sent and last_sent > timezone.now() - timedelta(minutes=1):
            return False

    recipient = get_system_email_recipient(current_user, email_type)

    if not recipient:
        return False

    _, created = SystemEmail.objects.get_or_create(
        user=current_user,
        recipient=recipient,
        email_type=email_type,
        status=SystemEmail.Status.PENDING,
    )

    return created


def queue_verification_email(user: AppUser) -> bool:
    return queue_system_email(user, SystemEmail.Type.EMAIL_VERIFICATION)


def queue_registration_rejected_email(user: AppUser) -> bool:
    return queue_system_email(user, SystemEmail.Type.REGISTRATION_REJECTED)


@transaction.atomic
def process_pending_system_email() -> None:
    candidate = (SystemEmail.objects
        .filter(status=SystemEmail.Status.PENDING)
        .filter(Q(next_attempt_at__isnull=True) | Q(next_attempt_at__lte=timezone.now()))
        .values_list('pk', 'user_id')
        .first()
    )

    if candidate is None:
        return

    email_id, user_id = candidate
    user = AppUser.objects.select_for_update().filter(pk=user_id).first()

    if user is None:
        return

    email = (SystemEmail.objects.select_for_update()
        .filter(pk=email_id, status=SystemEmail.Status.PENDING)
        .filter(Q(next_attempt_at__isnull=True) | Q(next_attempt_at__lte=timezone.now()))
        .first()
    )

    if email is None:
        return

    recipient = get_system_email_recipient(user, email.email_type)
    if recipient != email.recipient or not is_system_email_eligible(user, email.email_type):
        email.status = SystemEmail.Status.CANCELLED

    else:
        try:
            if email.email_type == SystemEmail.Type.EMAIL_VERIFICATION:
                sent = send_queued_verification_email(user) == 1

            elif email.email_type == SystemEmail.Type.REGISTRATION_REJECTED:
                sent = send_registration_rejected_email(user) == 1

            elif email.email_type == SystemEmail.Type.EMPLOYEE_REQUEST_APPROVED:
                sent = send_employee_request_result_email(user.email, EmployeeRequest.Status.APPROVED) == 1

            elif email.email_type == SystemEmail.Type.EMPLOYEE_REQUEST_REJECTED:
                sent = send_employee_request_result_email(user.email, EmployeeRequest.Status.REJECTED) == 1

            elif email.email_type == SystemEmail.Type.REGISTRATION_REQUESTED:
                sent = send_registration_requested_email(user, email.recipient) == 1

            elif email.email_type == SystemEmail.Type.EMPLOYEE_REQUEST_SUBMITTED:
                sent = send_employee_request_submitted_email(user, email.recipient) == 1

        except (SMTPException, OSError, ValueError) as exc:
            if is_temporary_email_error(exc):
                email.next_attempt_at = (timezone.now() + timedelta(minutes=5))
                email.save(update_fields=['next_attempt_at'])
                logger.warning('Temporary email error for system email %s: %s', email.pk, type(exc).__name__)
                return

            logger.error('Permanent email error for system email %s: %s', email.pk, type(exc).__name__)
            sent = False

        if sent:
            email.status = SystemEmail.Status.SENT

            if email.email_type == SystemEmail.Type.EMAIL_VERIFICATION:
                user.email_verification_sent_at = timezone.now()
                user.save(update_fields=['email_verification_sent_at'])
        else:
            email.status = SystemEmail.Status.FAILED

    email.processed_at = timezone.now()
    email.next_attempt_at = None
    email.save(update_fields=['status', 'processed_at', 'next_attempt_at'])


def is_system_email_eligible(user: AppUser, email_type: str) -> bool:
    if not user.is_active or not user.email:
        return False

    if email_type == SystemEmail.Type.EMAIL_VERIFICATION:
        return user.registration_status == AppUser.RegistrationStatus.APPROVED and not user.email_verified

    if email_type == SystemEmail.Type.REGISTRATION_REJECTED:
        return user.registration_status == AppUser.RegistrationStatus.REJECTED

    if email_type in (SystemEmail.Type.EMPLOYEE_REQUEST_APPROVED, SystemEmail.Type.EMPLOYEE_REQUEST_REJECTED):
        if user.registration_status != AppUser.RegistrationStatus.APPROVED or not user.email_verified:
            return False

        latest_status = (EmployeeRequest.objects
            .filter(user=user)
            .order_by('-created_at', '-pk')
            .values_list('status', flat=True)
            .first()
        )
        expected_status = (EmployeeRequest.Status.APPROVED if email_type == SystemEmail.Type.EMPLOYEE_REQUEST_APPROVED
            else EmployeeRequest.Status.REJECTED
        )

        return latest_status == expected_status

    if email_type == SystemEmail.Type.REGISTRATION_REQUESTED:
        return not user.is_superuser and user.registration_status == AppUser.RegistrationStatus.PENDING

    if email_type == SystemEmail.Type.EMPLOYEE_REQUEST_SUBMITTED:
        if user.is_superuser or user.registration_status != AppUser.RegistrationStatus.APPROVED or not user.email_verified:
            return False
        return EmployeeRequest.objects.filter(user=user, status=EmployeeRequest.Status.PENDING).exists()

    raise ValueError(f'Unsupported system email type: {email_type}')


@transaction.atomic
def process_pending_notification_email() -> None:
    notification = (Notification.objects
        .filter(email_status=EmailStatus.PENDING, email_sent_at__isnull=True)
        .filter(Q(email_next_attempt_at__isnull=True) | Q(email_next_attempt_at__lte=timezone.now()))
        .select_for_update(skip_locked=True, of=('self',))
        .select_related('recipient__person', 'recipient__employee', 'inspection__lab_stay__equipment__equipment_type')
        .order_by('pk')
        .first()
    )

    if notification is None:
        return

    recipient = notification.recipient
    inspection = notification.inspection

    if (
        notification.notification_type != NotificationType.ACTIVITY_ASSIGNED
        or not recipient.is_active
        or not recipient.email
        or not recipient.email_verified
        or get_access_state(recipient) != 'ready'
        or inspection.status in (Inspection.Status.COMPLETED, Inspection.Status.CANCELLED)
        or not inspection.assigned_employees.filter(user_id=recipient.pk, is_active=True).exists()
    ):
        notification.email_status = EmailStatus.CANCELLED

    else:
        try:
            sent = send_activity_assigned_email(notification) == 1

        except (SMTPException, OSError, ValueError) as exc:
            if is_temporary_email_error(exc):
                notification.email_next_attempt_at = (timezone.now() + timedelta(minutes=5))
                notification.save(update_fields=['email_next_attempt_at'])
                logger.warning('Temporary email error for notification %s: %s', notification.pk, type(exc).__name__)
                return

            logger.error('Permanent email error for notification %s: %s', notification.pk, type(exc).__name__)
            sent = False

        if sent:
            notification.email_status = EmailStatus.SENT
            notification.email_sent_at = timezone.now()
        else:
            notification.email_status = EmailStatus.FAILED

    notification.email_next_attempt_at = None
    notification.save(update_fields=['email_status', 'email_sent_at', 'email_next_attempt_at'])


@transaction.atomic
def process_pending_customer_reminder() -> None:
    reminder = (CustomerReminder.objects
        .filter(email_status=EmailStatus.PENDING, email_sent_at__isnull=True, email_failed_at__isnull=True)
        .filter(Q(email_next_attempt_at__isnull=True) | Q(email_next_attempt_at__lte=timezone.now()))
        .select_for_update(skip_locked=True, of=('self',))
        .select_related('customer', 'site')
        .order_by('pk')
        .first()
    )

    if reminder is None:
        return

    customer = reminder.customer
    site = reminder.site
    allowed_recipients = set(get_reminder_contacts(customer=customer, site=site).values_list('email', flat=True))

    if customer.email:
        allowed_recipients.add(customer.email)

    allowed_recipients = {email.strip().lower() for email in allowed_recipients}
    scope = {'equipment__customer_site__customer_id': customer.pk}

    if site is not None:
        scope['equipment__customer_site_id'] = site.pk

    if (not customer.is_active
            or (site is not None and ( not site.is_active or site.customer_id != customer.pk))
            or reminder.items.exclude(**scope).exists()
            or not reminder.recipients
            or not set(reminder.recipients).issubset(allowed_recipients)
    ):
        sent = False
        logger.warning('Reminder %s scope is no longer valid', reminder.pk)

    else:
        try:
            sent = send_customer_reminder_email(reminder) == 1

        except (SMTPException, OSError, ValueError) as exc:
            if is_temporary_email_error(exc):
                reminder.email_next_attempt_at = (timezone.now() + timedelta(minutes=5))
                reminder.save(update_fields=['email_next_attempt_at'])
                logger.warning('Temporary email error for reminder %s: %s', reminder.pk, type(exc).__name__)
                return

            logger.error('Permanent email error for reminder %s: %s', reminder.pk, type(exc).__name__)
            sent = False

    if sent:
        reminder.email_status = EmailStatus.SENT
        reminder.email_sent_at = timezone.now()
    else:
        reminder.email_status = EmailStatus.FAILED
        reminder.email_failed_at = timezone.now()

    reminder.email_next_attempt_at = None
    reminder.save(update_fields=['email_status', 'email_sent_at', 'email_failed_at', 'email_next_attempt_at'])