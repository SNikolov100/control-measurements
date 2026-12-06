from rest_framework import serializers
from .models import EquipmentType, Equipment


class EquipmentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = EquipmentType
        fields = (
            'id',
            'name',
            'short_name',
            'specialty',
            'description',
            'image',
            'default_interval_value',
            'default_interval_unit',
            'default_inspection_duration',
            'is_active',
        )
        read_only_fields = ('id',)


class EquipmentSummarySerializer(serializers.ModelSerializer):
    equipment_type = serializers.CharField(source='equipment_type.name', read_only=True)
    effective_image = serializers.ImageField(read_only=True)

    class Meta:
        model = Equipment
        fields = (
            'id',
            'equipment_type',
            'serial_number',
            'inventory_number',
            'model_name',
            'image',
            'effective_image',
        )
        read_only_fields = fields