from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Prefetch
from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from core.api_filters import StableOrderingFilter
from core.api_pagination import StandardResultsPagination
from employees.models import Employee
from .access import filter_inspections_for_user
from .api_permissions import CanViewInspections, CanPerformInspectionAction
from .filters import InspectionFilter
from .models import Inspection
from .serializers import InspectionSerializer, InspectionStartSerializer, InspectionInterruptSerializer, InspectionCompleteSerializer
from .services import start_inspection, interrupt_inspection, complete_inspection


class InspectionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = InspectionSerializer
    permission_classes = [CanViewInspections]
    pagination_class = StandardResultsPagination
    required_action_permission = None
    lookup_value_converter = 'int'

    filter_backends = [DjangoFilterBackend, filters.SearchFilter, StableOrderingFilter]
    filterset_class = InspectionFilter
    search_fields = (
        'lab_stay__equipment__equipment_type__name',
        'lab_stay__equipment__model_name',
        'lab_stay__equipment__serial_number',
        'lab_stay__equipment__inventory_number',
    )
    ordering_fields = (
        'id',
        'status',
        'inspection_type',
        'due_date',
        'planned_start',
        'actual_start',
        'actual_end',
        'estimated_duration',
        'lab_stay__equipment__equipment_type__name',
    )
    ordering = ('-id',)

    def get_queryset(self):
        queryset = (Inspection.objects
            .select_related('lab_stay__equipment__equipment_type')
            .prefetch_related(
                Prefetch(
                    'assigned_employees',
                    queryset=Employee.objects.select_related('person'),
                )
            )
            .order_by('-pk')
        )
        return filter_inspections_for_user(queryset, self.request.user)

    def filter_queryset(self, queryset):
        if self.action == 'list':
            return super().filter_queryset(queryset)
        return queryset

    def execute_action(self, request, service):
        inspection = self.get_object()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            inspection = service(inspection, actor=request.user, **serializer.validated_data)

        except DjangoValidationError as error:
            if hasattr(error, 'error_dict'):
                raise ValidationError(error.message_dict) from error

            raise ValidationError({'non_field_errors': error.messages}) from error

        return Response(InspectionSerializer(inspection, context=self.get_serializer_context()).data)

    @extend_schema(responses={200: InspectionSerializer})
    @action(
        detail=True,
        methods=['post'],
        serializer_class=InspectionStartSerializer,
        permission_classes=[CanPerformInspectionAction],
        required_action_permission='inspections.start_inspection',
    )
    def start(self, request, *args, **kwargs):
        return self.execute_action(request, start_inspection)

    @extend_schema(responses={200: InspectionSerializer})
    @action(
        detail=True,
        methods=['post'],
        serializer_class=InspectionInterruptSerializer,
        permission_classes=[CanPerformInspectionAction],
        required_action_permission='inspections.interrupt_inspection',
    )
    def interrupt(self, request, *args, **kwargs):
        return self.execute_action(request, interrupt_inspection)

    @extend_schema(responses={200: InspectionSerializer})
    @action(
        detail=True,
        methods=['post'],
        serializer_class=InspectionCompleteSerializer,
        permission_classes=[CanPerformInspectionAction],
        required_action_permission='inspections.complete_inspection',
    )
    def complete(self, request, *args, **kwargs):
        return self.execute_action(request, complete_inspection)