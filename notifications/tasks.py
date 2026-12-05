from celery import shared_task
from .services import (generate_scheduled_daily_lab_report, process_pending_daily_lab_reports,
    process_pending_system_email, process_pending_notification_email, process_pending_customer_reminder)


@shared_task(ignore_result=True, store_errors_even_if_ignored=True)
def process_daily_lab_reports() -> None:
    generate_scheduled_daily_lab_report()
    process_pending_daily_lab_reports()


@shared_task(ignore_result=True, store_errors_even_if_ignored=True)
def process_pending_system_emails() -> None:
    process_pending_system_email()


@shared_task(ignore_result=True, store_errors_even_if_ignored=True)
def process_pending_notification_emails() -> None:
    process_pending_notification_email()


@shared_task(ignore_result=True, store_errors_even_if_ignored=True)
def process_pending_customer_reminders() -> None:
    process_pending_customer_reminder()