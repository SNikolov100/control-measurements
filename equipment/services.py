from datetime import datetime
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.translation import gettext_lazy as translate
from inspections.models import Inspection
from inspections.services import register_pending_inspection, cancel_inspection
from .models import Equipment, EquipmentLabStay
from dataclasses import dataclass
from customers.models import CustomerContact
from equipment.selectors import with_handover_activity_data, is_ready_for_handover, is_site_ready_for_handover
from equipment.signals import notify_site_readiness_change


@dataclass(frozen=True)
class IntakeItem:
    equipment_id: int
    inspection_type: str
    stay_notes: str = ''
    inspection_notes: str = ''


@dataclass(frozen=True)
class HandoverItem:
    equipment_id: int
    lab_stay_id: int
    handover_reason: str = ''


@transaction.atomic
def receive_equipment(*, equipment_id: int, customer_site_id: int, inspection_type: str, actor, received_at: datetime | None = None,
    stay_notes: str = '', inspection_notes: str = '', intake_contact_id: int | None = None) -> Inspection:

    if not actor.has_perm('equipment.receive_equipment'):
        raise PermissionDenied

    try:
        equipment = Equipment.objects.select_for_update().get(pk=equipment_id)
    except Equipment.DoesNotExist:
        raise ValidationError(translate('The selected equipment is no longer available.'))

    if equipment.customer_site_id != customer_site_id:
        raise ValidationError(translate('The equipment does not belong to the selected customer site.'))

    if not equipment.is_active:
        raise ValidationError(translate('Inactive equipment cannot be received.'))

    if equipment.lab_stays.filter(handed_over_at__isnull=True).exists():
        raise ValidationError(translate('This equipment already has an open lab stay.'))

    if intake_contact_id is not None:
        if not CustomerContact.objects.filter(pk=intake_contact_id, site_id=customer_site_id, is_active=True).exists():
            raise ValidationError(translate('The selected contact is not available for this customer site.'))

    lab_stay = EquipmentLabStay.objects.create(
        equipment=equipment,
        received_at=received_at if received_at is not None else timezone.now(),
        received_by=actor,
        intake_contact_id=intake_contact_id,
        notes=stay_notes.strip(),
    )
    inspection = Inspection(
        lab_stay=lab_stay,
        inspection_type=inspection_type,
        status=Inspection.Status.PENDING,
        estimated_duration=equipment.estimated_inspection_duration,
        notes=inspection_notes.strip(),
    )

    return register_pending_inspection(inspection, actor=actor)


@transaction.atomic
def receive_equipment_batch(*, customer_site_id: int, items: tuple[IntakeItem, ...], actor, common_notes: str = '',
    intake_contact_id: int | None = None) -> list[Inspection]:

    if not actor.has_perm('equipment.receive_equipment'):
        raise PermissionDenied

    if not items:
        raise ValidationError(translate('Select at least one equipment item.'))

    equipment_ids = [item.equipment_id for item in items]

    if len(equipment_ids) != len(set(equipment_ids)):
        raise ValidationError(translate('Duplicate equipment items are not allowed.'))

    received_at = timezone.now()
    common_notes = common_notes.strip()
    inspections: list[Inspection] = []

    for item in sorted(items, key=lambda item: item.equipment_id):
        notes = []

        if common_notes:
            notes.append(f"{translate('Common notes')}: {common_notes}")

        if item.stay_notes.strip():
            notes.append(f"{translate('Individual notes')}: {item.stay_notes.strip()}")

        try:
            inspection = receive_equipment(
                equipment_id=item.equipment_id,
                customer_site_id=customer_site_id,
                inspection_type=item.inspection_type,
                actor=actor,
                received_at=received_at,
                stay_notes='\n\n'.join(notes),
                inspection_notes=item.inspection_notes,
                intake_contact_id=intake_contact_id,
            )

        except ValidationError as exc:
            raise ValidationError([f"{translate('Equipment')} #{item.equipment_id}: {message}" for message in exc.messages]) from exc
        inspections.append(inspection)

    return inspections


@transaction.atomic
def handover_equipment(*, equipment_id: int, lab_stay_id: int, customer_site_id: int, actor, handed_over_at: datetime | None = None,
    handover_contact_id: int | None = None, handover_notes: str = '', handover_reason: str = '') -> EquipmentLabStay:

    if not actor.has_perm('equipment.handover_equipment'):
        raise PermissionDenied

    try:
        equipment = Equipment.objects.select_for_update().get(pk=equipment_id)
        lab_stay = EquipmentLabStay.objects.select_for_update().get(pk=lab_stay_id, equipment_id=equipment.pk)

    except (Equipment.DoesNotExist, EquipmentLabStay.DoesNotExist):
        raise ValidationError(translate('The selected equipment lab stay is no longer available.'))

    if equipment.customer_site_id != customer_site_id:
        raise ValidationError(translate('The equipment does not belong to the selected customer site.'))

    stored_handed_over_at: datetime | None = lab_stay.handed_over_at
    if stored_handed_over_at is not None:
        raise ValidationError(translate('This equipment has already been handed over.'))

    if handover_contact_id is None:
        raise ValidationError(translate('A handover contact is required.'))

    if not CustomerContact.objects.filter(pk=handover_contact_id, site_id=customer_site_id, is_active=True).exists():
        raise ValidationError(translate('The selected contact is not available for this customer site.'))

    handed_over_at = handed_over_at if handed_over_at is not None else timezone.now()

    if handed_over_at < lab_stay.received_at:
        raise ValidationError(translate('Handover cannot precede equipment receipt.'))

    open_inspections = list(lab_stay.inspections.select_for_update()
        .filter(status__in=(Inspection.Status.PENDING, Inspection.Status.IN_PROGRESS, Inspection.Status.INTERRUPTED))
        .order_by('pk')[:2]
    )

    if len(open_inspections) > 1:
        raise ValidationError(translate('The equipment has multiple unfinished activities.'))

    if any(inspection.status == Inspection.Status.IN_PROGRESS for inspection in open_inspections):
        raise ValidationError(translate('An activity is currently in progress. Interrupt or complete the activity before handover.'))

    annotated_stay = with_handover_activity_data(EquipmentLabStay.objects.select_related('equipment')).get(pk=lab_stay.pk)
    ready_for_handover = is_ready_for_handover(annotated_stay)
    handover_reason = handover_reason.strip()

    if not ready_for_handover and not handover_reason:
        raise ValidationError(translate('A reason is required when the equipment is not ready for handover.'))

    if open_inspections:
        cancel_inspection(open_inspections[0], reason=handover_reason, actor=actor)

    lab_stay.handed_over_at = handed_over_at
    lab_stay.handed_over_by = actor
    lab_stay.handover_contact_id = handover_contact_id
    lab_stay.handover_notes = handover_notes.strip()
    lab_stay.handover_reason = handover_reason
    lab_stay.save(update_fields=('handed_over_at', 'handed_over_by', 'handover_contact', 'handover_notes', 'handover_reason', 'updated_at'))

    return lab_stay


@transaction.atomic
def handover_equipment_batch(*, customer_site_id: int, items: tuple[HandoverItem, ...], actor,
    handover_contact_id: int | None = None, handover_notes: str = '') -> list[EquipmentLabStay]:

    if not actor.has_perm('equipment.handover_equipment'):
        raise PermissionDenied

    if not items:
        raise ValidationError(translate('Select at least one equipment item.'))

    equipment_ids = [item.equipment_id for item in items]

    if len(equipment_ids) != len(set(equipment_ids)):
        raise ValidationError(translate('Duplicate equipment items are not allowed.'))

    was_ready = is_site_ready_for_handover(customer_site_id)
    handed_over_at = timezone.now()
    lab_stays: list[EquipmentLabStay] = []

    for item in sorted(items, key=lambda item: item.equipment_id):
        try:
            lab_stay = handover_equipment(
                equipment_id=item.equipment_id,
                lab_stay_id=item.lab_stay_id,
                customer_site_id=customer_site_id,
                actor=actor,
                handed_over_at=handed_over_at,
                handover_contact_id=handover_contact_id,
                handover_notes=handover_notes,
                handover_reason=item.handover_reason,
            )
        except ValidationError as exc:
            raise ValidationError([f"{translate('Equipment')} #{item.equipment_id}: {message}" for message in exc.messages]) from exc
        lab_stays.append(lab_stay)

    notify_site_readiness_change(
        customer_site_id=customer_site_id,
        was_ready=was_ready,
        is_ready=is_site_ready_for_handover(customer_site_id),
    )
    return lab_stays