from django.db.models import OuterRef, Subquery, Exists
from inspections.models import Inspection
from .models import EquipmentLabStay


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