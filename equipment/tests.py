from django.core.exceptions import ValidationError
from equipment.models import Equipment
from equipment.services import receive_equipment
from inspections.models import Inspection
from test_utils.base import BaseTestCase
from test_utils.factories import (create_employee_user, create_specialty,
    create_equipment_type, create_customer, create_customer_site, create_equipment)


class EquipmentIntakeTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.operator, _ = create_employee_user(username='test_operator', role='Operator')
        specialty = create_specialty()
        equipment_type = create_equipment_type(specialty=specialty)
        customer = create_customer()
        cls.site = create_customer_site(customer=customer)
        cls.equipment = create_equipment(site=cls.site, equipment_type=equipment_type, serial_number='001')

    def test_rejects_duplicate_equipment_intake(self):
        inspection = receive_equipment(equipment_id=self.equipment.pk, customer_site_id=self.site.pk, inspection_type=Inspection.InspectionType.PERIODIC, actor=self.operator)
        self.assertEqual(inspection.status, Inspection.Status.PENDING)
        self.equipment.refresh_from_db()

        self.assertEqual(self.equipment.status, Equipment.Status.WAITING_INSPECTION)

        with self.assertRaises(ValidationError):
            receive_equipment(equipment_id=self.equipment.pk, customer_site_id=self.site.pk, inspection_type=Inspection.InspectionType.PERIODIC, actor=self.operator)

        self.assertEqual(self.equipment.lab_stays.filter(handed_over_at__isnull=True, ).count(), 1)

        self.assertEqual(Inspection.objects.filter(lab_stay__equipment=self.equipment).count(), 1)