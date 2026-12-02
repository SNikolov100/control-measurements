from rest_framework import serializers
from .models import Inspection
from employees.serializers import EmployeeSummarySerializer
from equipment.serializers import EquipmentSummarySerializer


class InspectionSerializer(serializers.ModelSerializer):
    assigned_employees = EmployeeSummarySerializer(
        many=True,
        read_only=True,
    )
    equipment = EquipmentSummarySerializer(
        source='lab_stay.equipment',
        read_only=True,
    )
    status_display = serializers.CharField(
        source='get_status_display',
        read_only=True,
    )
    inspection_type_display = serializers.CharField(
        source='get_inspection_type_display',
        read_only=True,
    )

    class Meta:
        model = Inspection
        fields = (
            'id',
            'lab_stay',
            'equipment',
            'inspection_type',
            'inspection_type_display',
            'status',
            'status_display',
            'result',
            'assigned_employees',
            'due_date',
            'planned_start',
            'actual_start',
            'actual_end',
            'valid_until',
            'estimated_duration',
        )
        read_only_fields = fields


class InspectionStartSerializer(serializers.Serializer):
    ...


class InspectionInterruptSerializer(serializers.Serializer):
    ...


class InspectionCompleteSerializer(serializers.Serializer):
    result = serializers.ChoiceField(
        choices=Inspection.Result.choices,
    )
    result_notes = serializers.CharField(
        required=False,
        allow_blank=True,
        default='',
    )