from django_filters import rest_framework as filters
from .models import Inspection


class InspectionFilter(filters.FilterSet):
    equipment = filters.NumberFilter(
        field_name='lab_stay__equipment_id',
    )
    customer = filters.NumberFilter(
        field_name='lab_stay__equipment__customer_site__customer_id',
    )
    customer_site = filters.NumberFilter(
        field_name='lab_stay__equipment__customer_site_id',
    )
    employee = filters.NumberFilter(
        field_name='assigned_employees__pk',
        distinct=True,
    )
    completed_from = filters.DateFilter(
        method='filter_completed_from',
    )
    completed_to = filters.DateFilter(
        method='filter_completed_to',
    )

    class Meta:
        model = Inspection
        fields = ('status', 'inspection_type', 'result')

    def filter_completed_from(self, queryset, name, value):
        return queryset.filter(status=Inspection.Status.COMPLETED, actual_end__date__gte=value)

    def filter_completed_to(self, queryset, name, value):
        return queryset.filter(status=Inspection.Status.COMPLETED, actual_end__date__lte=value)