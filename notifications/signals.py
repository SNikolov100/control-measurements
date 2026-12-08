from django.db.models.signals import m2m_changed, post_save
from django.dispatch import receiver
from accounts.access import get_access_state
from employees.models import Employee, EmployeeRequest
from inspections.models import Inspection
from .choices import NotificationType, EmailStatus
from .models import Notification, SystemEmail
from equipment.signals import site_ready_for_handover
import logging
from accounts.models import AppUser
from .services import queue_system_email

logger = logging.getLogger(__name__)


@receiver(m2m_changed, sender=Inspection.assigned_employees.through, dispatch_uid='notifications.activity_assigned')
def notify_assigned_employees(sender, instance, action, reverse, pk_set, using, **kwargs):
    if action != 'post_add' or reverse or not pk_set:
        return

    employees = (Employee.objects.using(using)
        .filter(pk__in=pk_set, is_active=True, user__is_active=True)
        .select_related('user__person')
    )
    notifications = [
        Notification(
            recipient=employee.user,
            inspection=instance,
            notification_type=NotificationType.ACTIVITY_ASSIGNED,
            email_status=EmailStatus.PENDING,
        ) for employee in employees if get_access_state(employee.user) == 'ready'
    ]
    Notification.objects.using(using).bulk_create(notifications)


@receiver(site_ready_for_handover, dispatch_uid='notifications.site_ready_for_handover')
def notify_site_ready_for_handover(sender, customer_site_id, **kwargs):
    logger.info('Site %s is ready for handover.', customer_site_id)


@receiver(post_save, sender=AppUser, dispatch_uid='notifications.registration_requested')
def notify_registration_requested(sender, instance, created, raw, **kwargs):
    if raw or not created or instance.is_superuser:
        return

    queue_system_email(instance, SystemEmail.Type.REGISTRATION_REQUESTED)


@receiver(post_save, sender=EmployeeRequest, dispatch_uid='notifications.employee_request_submitted')
def notify_employee_request_submitted(sender, instance, created, raw, **kwargs):
    if raw or not created:
        return

    if instance.reconsidered_from_id is not None:
        return

    queue_system_email(instance.user, SystemEmail.Type.EMPLOYEE_REQUEST_SUBMITTED)