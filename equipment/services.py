from datetime import datetime
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction, DatabaseError, InterfaceError
from django.utils import timezone
from django.utils.translation import gettext_lazy as translate
from inspections.models import Inspection
from inspections.services import register_pending_inspection
from .models import Equipment, EquipmentLabStay
from dataclasses import dataclass
from typing import Literal
import logging


logger = logging.getLogger(__name__)

@dataclass(frozen=True)
class IntakeItem:
    equipment_id: int
    inspection_type: str
    stay_notes: str = ''
    inspection_notes: str = ''


@dataclass(frozen=True)
class IntakeItemResult:
    equipment_id: int
    inspection_type: str
    status: Literal['received', 'rejected', 'not_processed', 'unknown']
    lab_stay_id: int | None = None
    inspection_id: int | None = None
    errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class IntakeBatchResult:
    customer_site_id: int
    received_at: datetime
    items: tuple[IntakeItemResult, ...]

    @property
    def total_count(self) -> int:
        return len(self.items)

    @property
    def received_count(self) -> int:
        return sum(item.status == 'received' for item in self.items)

    @property
    def rejected_count(self) -> int:
        return sum(item.status == 'rejected' for item in self.items)

    @property
    def not_processed_count(self) -> int:
        return sum(item.status == 'not_processed' for item in self.items)

    @property
    def unknown_count(self) -> int:
        return sum(item.status == 'unknown' for item in self.items)

    @property
    def is_interrupted(self) -> bool:
        return self.unknown_count > 0 or self.not_processed_count > 0


@transaction.atomic
def receive_equipment(
    *,
    equipment_id: int,
    customer_site_id: int,
    inspection_type: str,
    actor,
    received_at: datetime | None = None,
    stay_notes: str = '',
    inspection_notes: str = '',
) -> Inspection:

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

    lab_stay = EquipmentLabStay.objects.create(
        equipment=equipment,
        received_at=received_at if received_at is not None else timezone.now(),
        received_by=actor,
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


def receive_equipment_batch(
    *,
    customer_site_id: int,
    items: tuple[IntakeItem, ...],
    actor,
    common_notes: str = '',
) -> IntakeBatchResult:

    if not actor.has_perm('equipment.receive_equipment'):
        raise PermissionDenied

    if not transaction.get_autocommit():
        raise RuntimeError('Batch intake requires autocommit mode.')

    if not items:
        raise ValidationError(translate('Select at least one equipment item.'))

    equipment_ids = [item.equipment_id for item in items]

    if len(equipment_ids) != len(set(equipment_ids)):
        raise ValidationError(translate('Duplicate equipment items are not allowed.'))

    received_at = timezone.now()
    common_notes = common_notes.strip()
    results: list[IntakeItemResult] = []

    for index, item in enumerate(items):
        notes = []

        if common_notes:
            notes.append(f"{translate('Common notes')}: {common_notes}")

        if item.stay_notes.strip():
            notes.append(f"{translate('Individual notes')}: {item.stay_notes.strip()}")
        stay_notes = '\n\n'.join(notes)
        try:
            inspection = receive_equipment(
                equipment_id=item.equipment_id,
                customer_site_id=customer_site_id,
                inspection_type=item.inspection_type,
                actor=actor,
                received_at=received_at,
                stay_notes=stay_notes,
                inspection_notes=item.inspection_notes,
            )

        except ValidationError as exc:
            results.append(
                IntakeItemResult(
                    equipment_id=item.equipment_id,
                    inspection_type=item.inspection_type,
                    status='rejected',
                    errors=tuple(exc.messages)))

        except (DatabaseError, InterfaceError) as exc:
            logger.error('Database error during equipment intake. Equipment ID: %s. Error type: %s.',item.equipment_id, type(exc).__name__)
            results.append(
                IntakeItemResult(
                    equipment_id=item.equipment_id,
                    inspection_type=item.inspection_type,
                    status='unknown',
                    errors=(str(translate('The intake result could not be confirmed.')),),
                )
            )

            for remaining_item in items[index + 1:]:
                results.append(
                    IntakeItemResult(
                        equipment_id=remaining_item.equipment_id,
                        inspection_type=remaining_item.inspection_type,
                        status='not_processed',
                        errors=(str(translate('The intake operation was interrupted.')),),
                    )
                )
            break

        else:
            results.append(
                IntakeItemResult(
                    equipment_id=item.equipment_id,
                    inspection_type=item.inspection_type,
                    status='received',
                    lab_stay_id=inspection.lab_stay_id,
                    inspection_id=inspection.pk,
                )
            )

    return IntakeBatchResult(customer_site_id=customer_site_id, received_at=received_at, items=tuple(results))