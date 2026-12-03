from django.db.models import OuterRef, Subquery, Exists, Case, When, Value, BooleanField
from inspections.models import Inspection
from .models import EquipmentLabStay, Equipment
from inspections.constants import VALIDITY_RENEWAL_TYPES
from datetime import date


def with_current_validity(queryset):
    latest_validity = (Inspection.objects
        .filter(
            lab_stay__equipment_id=OuterRef('pk'),
            status=Inspection.Status.COMPLETED,
            result=Inspection.Result.PASSED,
            valid_until__isnull=False,
        )
        .order_by('-actual_end', '-pk')
        .values('valid_until')[:1]
    )

    return queryset.annotate(current_valid_until=Subquery(latest_validity))


def with_open_lab_stay(queryset):
    open_lab_stays = EquipmentLabStay.objects.filter(equipment_id=OuterRef('pk'), handed_over_at__isnull=True)
    return queryset.annotate(has_open_lab_stay=Exists(open_lab_stays))


def with_open_activity(queryset):
    open_activities = Inspection.objects.filter(
        lab_stay__equipment_id=OuterRef('pk'),
        status__in=(Inspection.Status.PENDING, Inspection.Status.IN_PROGRESS, Inspection.Status.INTERRUPTED),
    )
    return queryset.annotate(has_open_activity=Exists(open_activities))

def get_intake_equipment(customer_site_id: int):
    queryset = (Equipment.objects
                .filter( customer_site_id=customer_site_id)
                .select_related('equipment_type', 'equipment_type__specialty'))
    queryset = with_open_lab_stay(queryset)
    queryset = with_open_activity(queryset)
    return with_current_validity(queryset)

def filter_intake_eligible(queryset):
    return queryset.filter(
        is_active=True,
        has_open_lab_stay=False,
        has_open_activity=False,
        status__in=(Equipment.Status.IN_SERVICE, Equipment.Status.UNDER_REPAIR, Equipment.Status.WAITING_REINSPECTION),
    )

def with_handover_activity_data(queryset):
    inspections = Inspection.objects.filter(lab_stay_id=OuterRef('pk'))
    open_inspections = inspections.filter(status__in=(Inspection.Status.PENDING, Inspection.Status.IN_PROGRESS, Inspection.Status.INTERRUPTED))
    latest_inspection = inspections.order_by('-pk')
    active_inspections = inspections.filter(status=Inspection.Status.IN_PROGRESS)

    return queryset.annotate(
        has_open_activity=Exists(open_inspections),
        latest_activity_type=Subquery(latest_inspection.values('inspection_type')[:1]),
        latest_activity_status=Subquery(latest_inspection.values('status')[:1]),
        latest_activity_result=Subquery(latest_inspection.values('result')[:1]),
        has_active_activity=Exists(active_inspections),
    )


def is_ready_for_handover(stay: EquipmentLabStay) -> bool:
    return (
        stay.handed_over_at is None
        and not stay.has_open_activity
        and stay.equipment.status == Equipment.Status.IN_SERVICE
        and stay.latest_activity_status == Inspection.Status.COMPLETED
        and stay.latest_activity_result == Inspection.Result.PASSED
        and stay.latest_activity_type in VALIDITY_RENEWAL_TYPES
    )

def get_handover_lab_stays(customer_site_id: int):
    queryset = (EquipmentLabStay.objects
        .filter(equipment__customer_site_id=customer_site_id, handed_over_at__isnull=True)
        .select_related('equipment', 'equipment__equipment_type', 'equipment__equipment_type__specialty')
    )

    return with_handover_activity_data(queryset)


def with_latest_stay_completion(queryset):
    latest_stay = EquipmentLabStay.objects.filter(equipment_id=OuterRef('pk')).order_by('-received_at', '-pk')

    return queryset.annotate(latest_stay_has_completed_activity=Subquery(latest_stay.values('has_completed_activity')[:1]))


def get_active_equipment_outside_lab():
    queryset = Equipment.objects.filter(is_active=True)
    queryset = with_open_lab_stay(queryset)
    queryset = queryset.filter(has_open_lab_stay=False)
    return with_current_validity(queryset)


def get_due_equipment(end_date: date):
    return (get_active_equipment_outside_lab()
        .filter(current_valid_until__lte=end_date)
        .select_related(
            'equipment_type',
            'equipment_type__specialty',
            'customer_site',
            'customer_site__customer',
        )
        .order_by(
            'customer_site__customer__company_name',
            'customer_site__name',
            'current_valid_until',
            'serial_number',
            'pk',
        )
    )


def get_current_lab_stays(*, customer_id: int | None = None, customer_site_id: int | None = None) -> list[EquipmentLabStay]:
    queryset = (EquipmentLabStay.objects
        .filter(handed_over_at__isnull=True)
        .select_related(
            'equipment',
            'equipment__equipment_type',
            'equipment__equipment_type__specialty',
            'equipment__customer_site',
            'equipment__customer_site__customer',
        )
        .order_by(
            'equipment__customer_site__customer__company_name',
            'equipment__customer_site__name',
            'equipment__equipment_type__name',
            'equipment__serial_number',
            'pk',
        )
    )

    if customer_id is not None:
        queryset = queryset.filter(equipment__customer_site__customer_id=customer_id)

    if customer_site_id is not None:
        queryset = queryset.filter(equipment__customer_site_id=customer_site_id)

    lab_stays = list(with_handover_activity_data(queryset))

    for stay in lab_stays:
        stay.ready_for_handover = is_ready_for_handover(stay)

    return lab_stays


def get_lab_stay_counts(lab_stays: list[EquipmentLabStay]) -> dict[str, int]:
    total_equipment = len(lab_stays)
    ready_for_handover = sum(1 for stay in lab_stays if stay.ready_for_handover)
    without_completed_activity = sum(1 for stay in lab_stays if not stay.has_completed_activity)

    return {
        'total_equipment': total_equipment,
        'ready_for_handover': ready_for_handover,
        'not_ready_for_handover': (total_equipment - ready_for_handover),
        'without_completed_activity': without_completed_activity,
    }


def is_site_ready_for_handover(customer_site_id: int) -> bool:
    lab_stays = get_current_lab_stays(customer_site_id=customer_site_id)

    return bool(lab_stays) and all(stay.ready_for_handover for stay in lab_stays)