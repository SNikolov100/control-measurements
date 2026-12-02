from rest_framework import serializers
from .models import Employee


class EmployeeSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Employee
        fields = ('id', 'full_name')
        read_only_fields = fields