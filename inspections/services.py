from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils.translation import gettext_lazy as translate
from django.utils import timezone
from inspections.models import Inspection, InspectionHistory
from equipment.models import Equipment, EquipmentLabStay
from employees.models import Employee
from inspections.utils import calculate_valid_until
from datetime import datetime
from equipment.signals import notify_site_readiness_change, notify_site_readiness_change
from inspections.constants import INSPECTION_TYPES, VALIDITY_RENEWAL_TYPES
from equipment.selectors import is_site_ready_for_handover



def record_inspection_event(
    inspection: Inspection,
    event_type: str,
    *,
    actor=None,
    previous_status: str = '',
    new_status: str = '',
    description: str = '',
    details: dict | None = None,
) -> InspectionHistory:

    return InspectionHistory.objects.create(
        inspection=inspection,
        event_type=event_type,
        actor=actor,
        previous_status=previous_status,
        new_status=new_status,
        description=description,
        details=details if details is not None else {},
    )

def get_assigned_employees_snapshot(inspection: Inspection) -> list[dict]:
    return [{'id': employee.pk, 'name': employee.full_name}
        for employee in (inspection.assigned_employees.select_related('person').order_by('pk'))
    ]


def get_in_progress_inspections():
    return Inspection.objects.filter(status=Inspection.Status.IN_PROGRESS)


def get_busy_employee_ids():
    return (get_in_progress_inspections()
        .filter(assigned_employees__isnull=False)
        .values_list('assigned_employees__id', flat=True)
        .distinct()
    )

def get_allowed_inspection_types(equipment):
    allowed_types_by_status = {
        equipment.Status.IN_SERVICE: (
            Inspection.InspectionType.PERIODIC.value,
            Inspection.InspectionType.EXTRAORDINARY.value,
            Inspection.InspectionType.REPAIR.value,
        ),
        equipment.Status.UNDER_REPAIR: (Inspection.InspectionType.REPAIR.value,),
        equipment.Status.WAITING_REINSPECTION: (Inspection.InspectionType.REINSPECTION.value,),
    }
    return allowed_types_by_status.get(equipment.status, (),)



@transaction.atomic
def register_pending_inspection(inspection: Inspection, *, actor=None) -> Inspection:
    if inspection.pk is not None:
        raise ValidationError(translate('The activity has already been saved.'))

    if inspection.status != inspection.Status.PENDING:
        raise ValidationError({'status': translate('A newly registered activity must have Pending status.')})

    if not inspection.lab_stay_id:
        raise ValidationError(translate('An equipment lab stay is required.'))

    try:
        equipment_id = EquipmentLabStay.objects.values_list('equipment_id', flat=True).get(pk=inspection.lab_stay_id)
        equipment = Equipment.objects.select_for_update().get(pk=equipment_id)
        lab_stay = EquipmentLabStay.objects.select_for_update().get(pk=inspection.lab_stay_id, equipment_id=equipment.pk)

    except (Equipment.DoesNotExist, EquipmentLabStay.DoesNotExist):
        raise ValidationError(translate('The selected equipment lab stay is no longer available.'))

    handed_over_at: datetime | None = lab_stay.handed_over_at

    if handed_over_at is not None:
        raise ValidationError(translate('An activity cannot be registered for a closed lab stay.'))

    inspection.lab_stay = lab_stay
    another_open_activity = (Inspection.objects
        .filter(
            lab_stay__equipment_id=equipment.pk,
            status__in=(Inspection.Status.PENDING, Inspection.Status.IN_PROGRESS, Inspection.Status.INTERRUPTED),
        )
        .exists()
    )

    if another_open_activity:
        raise ValidationError(translate('This equipment already has another open activity.'))

    allowed_inspection_types = get_allowed_inspection_types(equipment)
    if inspection.inspection_type not in allowed_inspection_types:
        if equipment.status == equipment.Status.UNDER_REPAIR:
            message = translate('Only a repair activity can be created while the equipment is under repair.')
        elif equipment.status == equipment.Status.WAITING_REINSPECTION:
            message = translate('Only a reinspection can be created while the equipment is waiting for reinspection.')
        else:
            message = translate('A new activity cannot be created while the equipment is in its current status.')

        raise ValidationError({'inspection_type': message})

    if inspection.inspection_type == Inspection.InspectionType.REPAIR and not inspection.notes.strip():
        raise ValidationError({'notes': translate('Describe the fault or the reason for opening the repair activity.')})

    previous_status = equipment.status
    inspection.previous_equipment_status = previous_status

    if inspection.inspection_type in INSPECTION_TYPES:
        new_equipment_status = equipment.Status.WAITING_INSPECTION

    elif inspection.inspection_type == inspection.InspectionType.REPAIR:
        new_equipment_status = equipment.Status.UNDER_REPAIR

    elif inspection.inspection_type == inspection.InspectionType.REINSPECTION:
        if equipment.status != equipment.Status.WAITING_REINSPECTION:
            raise ValidationError(
                {'inspection_type': translate('A reinspection after repair can be created only when the equipment is waiting for reinspection.')}
            )

        new_equipment_status = equipment.Status.WAITING_REINSPECTION

    else:
        raise ValidationError({'inspection_type': translate('Unsupported activity type.')})

    inspection.full_clean()
    inspection.save()
    equipment.change_status(new_equipment_status, reason=f'Inspection #{inspection.pk} registered: {inspection.get_inspection_type_display()}.')
    record_inspection_event(
        inspection,
        InspectionHistory.EventType.REGISTERED,
        actor=actor,
        new_status=inspection.status,
        description='New activity registered.',
        details={'inspection_type': inspection.inspection_type},
    )

    return inspection

def _get_locked_inspection_objects(inspection_id: int)-> tuple[Equipment, EquipmentLabStay, Inspection]:
    try:
        lab_stay_id, equipment_id = Inspection.objects.values_list('lab_stay_id', 'lab_stay__equipment_id').get(pk=inspection_id)
        equipment = Equipment.objects.select_for_update().get(pk=equipment_id)
        lab_stay = EquipmentLabStay.objects.select_for_update().get(pk=lab_stay_id, equipment_id=equipment.pk)
        inspection = Inspection.objects.select_for_update().get(pk=inspection_id, lab_stay_id=lab_stay.pk)

    except (Equipment.DoesNotExist, EquipmentLabStay.DoesNotExist, Inspection.DoesNotExist):
        raise ValidationError(translate('The selected activity is no longer available.'))

    return equipment, lab_stay, inspection


@transaction.atomic
def start_inspection(inspection: Inspection, *, actor=None) ->Inspection:
    if inspection.pk is None:
        raise ValidationError(translate('The activity must be saved before it can be started.'))

    equipment, lab_stay, inspection = _get_locked_inspection_objects(inspection.pk)
    handed_over_at: datetime | None = lab_stay.handed_over_at

    if handed_over_at is not None:
        raise ValidationError(translate('An activity cannot be started for a closed lab stay.'))

    if not inspection.can_change_status_to(inspection.Status.IN_PROGRESS):
        raise ValidationError({'status': translate('The activity cannot be started from its current status.')})

    another_activity_in_progress = (Inspection.objects
        .filter(lab_stay__equipment_id=equipment.pk, status=Inspection.Status.IN_PROGRESS)
        .exclude(pk=inspection.pk)
        .exists()
    )

    if another_activity_in_progress:
        raise ValidationError({'status': translate('This equipment already has another activity in progress.')})

    assigned_employees = inspection.assigned_employees.all()
    employee_ids = list(assigned_employees.values_list('pk', flat=True))
    list(Employee.objects.select_for_update().filter(pk__in=employee_ids).order_by('pk'))
    if not assigned_employees.exists():
        raise ValidationError(
            {'assigned_employees': translate('At least one employee must be assigned before the activity can start.')}
        )

    inactive_employees = assigned_employees.filter(is_active=False)
    if inactive_employees.exists():
        raise ValidationError({'assigned_employees': translate('Inactive employees cannot be assigned to an activity.')})

    required_specialty = equipment.equipment_type.specialty
    unqualified_employees = assigned_employees.exclude(specialties=required_specialty)
    if unqualified_employees.exists():
        raise ValidationError(
            {'assigned_employees': translate('All assigned employees must have the specialty required for this activity.')}
        )

    busy_employees = list(assigned_employees.filter(pk__in=get_busy_employee_ids()).select_related('person'))
    if busy_employees:
        names = ', '.join(employee.full_name for employee in busy_employees)
        raise ValidationError({
            'assigned_employees': translate('The activity cannot be started. The following employees are busy: %(names)s') % {'names': names}
        })

    if inspection.inspection_type == inspection.InspectionType.REINSPECTION:
        allowed_equipment_statuses = {equipment.Status.WAITING_REINSPECTION}

    elif inspection.inspection_type == inspection.InspectionType.REPAIR:
        allowed_equipment_statuses = {equipment.Status.UNDER_REPAIR}

    else:
        allowed_equipment_statuses = {equipment.Status.WAITING_INSPECTION}

    if equipment.status not in allowed_equipment_statuses:
        raise ValidationError({
                'status': translate('The equipment is not in the expected status for starting this activity.')
            }
        )

    previous_status = inspection.status
    if previous_status == Inspection.Status.INTERRUPTED:
        event_type = InspectionHistory.EventType.RESUMED
        description = 'Activity resumed.'
    else:
        event_type = InspectionHistory.EventType.STARTED
        description = 'Activity started.'

    inspection.status = inspection.Status.IN_PROGRESS
    inspection.actual_start = timezone.now()
    inspection.save(update_fields={'status', 'actual_start', })

    if inspection.inspection_type == inspection.InspectionType.REPAIR:
        equipment_status = equipment.Status.UNDER_REPAIR
    else:
        equipment_status = equipment.Status.UNDER_INSPECTION

    equipment.change_status(
        equipment_status,
        reason=f"Inspection #{inspection.pk} started: {inspection.get_inspection_type_display()}."
    )
    record_inspection_event(
        inspection,
        event_type,
        actor=actor,
        previous_status=previous_status,
        new_status=inspection.status,
        description=description,
        details={'employees':
                     [{'id': employee.pk, 'name': employee.full_name}
                      for employee in assigned_employees.select_related('person')],
        },
    )
    return inspection

@transaction.atomic
def interrupt_inspection(inspection: Inspection, *, actor=None) -> Inspection:
    if inspection.pk is None:
        raise ValidationError(translate('The activity must be saved before it can be interrupted.'))

    equipment, lab_stay, inspection =  _get_locked_inspection_objects(inspection.pk)
    handed_over_at: datetime | None = lab_stay.handed_over_at

    if handed_over_at is not None:
        raise ValidationError(translate('An activity cannot be interrupted for a closed lab stay.'))

    if not inspection.can_change_status_to(Inspection.Status.INTERRUPTED):
        raise ValidationError({'status': translate('The activity cannot be interrupted from its current status.')})

    if inspection.inspection_type == Inspection.InspectionType.REPAIR:
        equipment_status = equipment.Status.UNDER_REPAIR

    elif inspection.inspection_type == Inspection.InspectionType.REINSPECTION:
        equipment_status = equipment.Status.WAITING_REINSPECTION

    else:
        equipment_status = equipment.Status.WAITING_INSPECTION

    previous_status = inspection.status
    inspection.status = Inspection.Status.INTERRUPTED
    inspection.save(update_fields=('status',))
    equipment.change_status(equipment_status, reason=f'Inspection #{inspection.pk} interrupted.')
    record_inspection_event(
        inspection,
        InspectionHistory.EventType.INTERRUPTED,
        actor=actor,
        previous_status=previous_status,
        new_status=inspection.status,
        description='Activity interrupted.',
        details={'employees':
                     [{'id': employee.pk, 'name': employee.full_name}
                      for employee in inspection.assigned_employees.select_related('person')]
                 }
    )

    return inspection

@transaction.atomic
def complete_inspection(inspection: Inspection, result='', result_notes='', *, actor=None) -> Inspection:
    if inspection.pk is None:
        raise ValidationError(translate('The activity must be saved before it can be completed.'))

    equipment, lab_stay, inspection = (_get_locked_inspection_objects(inspection.pk))
    handed_over_at: datetime | None = lab_stay.handed_over_at

    if handed_over_at is not None:
        raise ValidationError(translate('An activity cannot be completed for a closed lab stay.'))

    if not inspection.can_change_status_to(inspection.Status.COMPLETED):
        raise ValidationError({'status': translate('The activity cannot be completed from its current status.')})

    if result not in inspection.Result.values:
        raise ValidationError({'result': translate('A valid result is required to complete this activity.')})

    result_notes = result_notes.strip()
    if inspection.inspection_type == inspection.InspectionType.REPAIR.value and not result_notes:
        raise ValidationError({'result_notes': translate('Describe the repair work performed and the final repair outcome.')})

    if result == inspection.Result.FAILED.value and not result_notes:
        raise ValidationError({'result_notes': translate('Describe why the activity was unsuccessful.')})

    if inspection.inspection_type == inspection.InspectionType.REPAIR.value:
        if result == inspection.Result.PASSED.value:
            equipment_status = equipment.Status.WAITING_REINSPECTION
        else:
            equipment_status = equipment.Status.UNDER_REPAIR

    elif result == inspection.Result.PASSED.value:
        equipment_status = equipment.Status.IN_SERVICE

    else:
        equipment_status = equipment.Status.UNDER_REPAIR

    previous_status = inspection.status
    inspection.status = inspection.Status.COMPLETED
    inspection.result = result
    inspection.result_notes = result_notes
    inspection.actual_end = timezone.now()
    inspection.valid_until = None

    if result == Inspection.Result.PASSED and inspection.inspection_type in VALIDITY_RENEWAL_TYPES:
        inspection.valid_until = calculate_valid_until(
            start_date=timezone.localdate(inspection.actual_end),
            interval_value=equipment.inspection_interval_value,
            interval_unit=equipment.inspection_interval_unit,
        )

    inspection.save(update_fields=('status', 'result', 'result_notes', 'actual_end', 'valid_until'))
    EquipmentLabStay.objects.filter(pk=inspection.lab_stay_id, has_completed_activity=False).update(has_completed_activity=True)
    equipment.change_status(
        equipment_status,
        reason=f'Inspection #{inspection.pk} completed: {inspection.get_inspection_type_display()}.',
        notes=inspection.result_notes,
    )
    record_inspection_event(
        inspection,
        InspectionHistory.EventType.COMPLETED,
        actor=actor,
        previous_status=previous_status,
        new_status=inspection.status,
        description='Activity completed.',
        details={
            'result': inspection.result,
            'result_notes': inspection.result_notes,
            'valid_until': (inspection.valid_until.isoformat() if inspection.valid_until is not None else None),
            'employees': [{'id': employee.pk, 'name': employee.full_name} for employee in inspection.assigned_employees.select_related('person')],
        },
    )
    if inspection.result == Inspection.Result.PASSED and inspection.inspection_type in VALIDITY_RENEWAL_TYPES:
        notify_site_readiness_change(
            customer_site_id=equipment.customer_site_id,
            was_ready=False,
            is_ready=is_site_ready_for_handover(equipment.customer_site_id),
        )
    return inspection


@transaction.atomic
def cancel_inspection(inspection: Inspection,reason: str, *, actor=None) -> Inspection:
    if inspection.pk is None:
        raise ValidationError(translate('The activity must be saved before it can be cancelled.'))

    equipment, lab_stay, inspection = _get_locked_inspection_objects(inspection.pk)
    handed_over_at: datetime | None = lab_stay.handed_over_at

    if handed_over_at is not None:
        raise ValidationError(translate('An activity cannot be cancelled for a closed lab stay.'))

    if not inspection.can_change_status_to(inspection.Status.CANCELLED):
        raise ValidationError({'status': translate('The activity cannot be cancelled from its current status.')})

    reason = reason.strip()

    if not reason:
        raise ValidationError({'cancellation_reason': translate('A cancellation reason is required.')})

    was_started = inspection.status in (inspection.Status.IN_PROGRESS, inspection.Status.INTERRUPTED)
    restored_status = inspection.previous_equipment_status or equipment.Status.IN_SERVICE


    previous_status = inspection.status
    inspection.status = inspection.Status.CANCELLED
    inspection.cancellation_reason = reason
    update_fields = {'status', 'cancellation_reason'}

    if was_started and not inspection.actual_end:
        inspection.actual_end = timezone.now()
        update_fields.add('actual_end')

    inspection.save(update_fields=update_fields)
    equipment.change_status(restored_status,
        reason=f'Inspection #{inspection.pk} cancelled: {inspection.get_inspection_type_display()}.',
        notes=reason,
    )
    record_inspection_event(
        inspection,
        InspectionHistory.EventType.CANCELLED,
        actor=actor,
        previous_status=previous_status,
        new_status=inspection.status,
        description='Activity cancelled.',
        details={
            'cancellation_reason': inspection.cancellation_reason,
            'employees': [{'id': employee.pk, 'name': employee.full_name} for employee in inspection.assigned_employees.select_related('person')]
        },
    )

    return inspection

