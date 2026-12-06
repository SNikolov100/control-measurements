from django.db.models import Exists, OuterRef
from equipment.models import EquipmentLabStay
from inspections.models import Inspection


def with_contact_usage(queryset):
    return queryset.annotate(
        is_used=(
            Exists(Inspection.objects.filter(customer_contact_id=OuterRef('pk')))
            | Exists(EquipmentLabStay.objects.filter(intake_contact_id=OuterRef('pk')))
            | Exists(EquipmentLabStay.objects.filter(handover_contact_id=OuterRef('pk')))
        )
    )