from datetime import date, timedelta
from django.test import SimpleTestCase
from equipment.models import EquipmentType, Equipment
from inspections.utils import calculate_valid_until
from django.urls import reverse
from rest_framework.test import APIClient
from inspections.models import Inspection, InspectionHistory
from test_utils.base import BaseTestCase
from test_utils.factories import (create_person, create_employee, create_employee_user, create_superuser,
    create_specialty, create_equipment_type, create_customer, create_customer_site, create_assigned_inspection,
    create_equipment, create_lab_stay, create_inspection)
from django.utils import timezone
from inspections.services import start_inspection, complete_inspection


class CalculateValidUntilTests(SimpleTestCase):
    def test_calculates_interval_in_days(self):
        start_date = date(2026, 12, 6)
        result = calculate_valid_until(start_date, 10, EquipmentType.IntervalUnit.DAYS)
        self.assertEqual(result, date(2026, 12, 16))

    def test_calculates_end_of_the_month(self):
        start_date = date(2026, 1, 31)
        result = calculate_valid_until(start_date, 1, EquipmentType.IntervalUnit.MONTHS)
        self.assertEqual(result, date(2026, 2, 28))

    def test_adjusts_leap_day_to_non_leap_year(self):
        start_date = date(2024, 2, 29)
        result = calculate_valid_until(start_date, 1, EquipmentType.IntervalUnit.YEARS)
        self.assertEqual(result, date(2025, 2, 28))

    def test_rejects_zero_interval(self):
        with self.assertRaises(ValueError):
            calculate_valid_until(date(2026, 12, 6), 0, EquipmentType.IntervalUnit.MONTHS)



class InspectionAccessTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user, cls.employee = create_employee_user(username='test_employee')
        cls.operator, cls.operator_employee = create_employee_user(username='test_operator', role='Operator')
        other_person = create_person(first_name='Other', last_name='Employee', phone='')
        other_employee = create_employee(person=other_person)
        admin = create_superuser()
        specialty = create_specialty()
        equipment_type = create_equipment_type(specialty=specialty)
        customer = create_customer()
        site = create_customer_site(customer=customer)
        cls.own_inspection = create_assigned_inspection(
            site=site,
            equipment_type=equipment_type,
            actor=admin,
            employee=cls.employee,
            serial_number='001',
        )
        cls.other_inspection = create_assigned_inspection(
            site=site,
            equipment_type=equipment_type,
            actor=admin,
            employee=other_employee,
            serial_number='002',
        )


    def setUp(self):
        self.client.force_login(self.user)
        self.api_client = APIClient()
        self.api_client.force_login(self.user)

    def test_employee_can_view_own_inspection(self):
        response = self.client.get(reverse('inspections:details', args=[self.own_inspection.pk]))
        self.assertEqual(response.status_code, 200)
        response = self.api_client.get(reverse('api-inspection-detail', args=[self.own_inspection.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id'], self.own_inspection.pk)

    def test_employee_cannot_view_other_inspection(self):
        response = self.client.get(reverse('inspections:details', args=[self.other_inspection.pk]))
        self.assertEqual(response.status_code, 404)
        response = self.api_client.get(reverse('api-inspection-detail', args=[self.other_inspection.pk]))
        self.assertEqual(response.status_code, 404)

    def test_employee_cannot_start_other_inspection(self):
        response = self.client.post(
            reverse('inspections:start', args=[self.other_inspection.pk]),
            {},
        )
        self.assertEqual(response.status_code, 404)

        response = self.api_client.post(
            reverse('api-inspection-start', args=[self.other_inspection.pk]),
            {},
            format='json',
        )
        self.assertEqual(response.status_code, 404)

        self.other_inspection.refresh_from_db()
        self.assertEqual(self.other_inspection.status, Inspection.Status.PENDING)
        self.assertIsNone(self.other_inspection.actual_start)


    def test_operator_can_view_other_inspection(self):
        self.client.force_login(self.operator)
        self.api_client.force_login(self.operator)

        response = self.client.get(reverse('inspections:details', args=[self.other_inspection.pk]))
        self.assertEqual(response.status_code, 200)

        response = self.api_client.get(reverse('api-inspection-detail', args=[self.other_inspection.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['id'], self.other_inspection.pk)


    def test_operator_can_access_lab_workflows(self):
        urls = ('equipment:intake-customer', 'equipment:handover-customer')
        for url_name in urls:
            with self.subTest(url_name=url_name):
                url = reverse(url_name)

                self.client.force_login(self.user)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

                self.client.force_login(self.operator)
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)


    def test_operator_cannot_access_admin_workflows(self):
        self.client.force_login(self.operator)
        urls = ('accounts:pending_registrations', 'employees:pending-requests')
        for url_name in urls:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 403)


class InspectionCompletionTests(BaseTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user, cls.employee = create_employee_user(username='test_employee')
        admin = create_superuser()
        specialty = create_specialty()
        cls.employee.specialties.add(specialty)
        equipment_type = create_equipment_type(specialty=specialty)
        customer = create_customer()
        site = create_customer_site(customer=customer)
        cls.equipment = create_equipment(
            site=site,
            equipment_type=equipment_type,
            serial_number='001',
            interval_value=30,
            interval_unit=EquipmentType.IntervalUnit.DAYS,
            status=Equipment.Status.WAITING_INSPECTION,
        )
        cls.lab_stay = create_lab_stay(equipment=cls.equipment, actor=admin)
        cls.inspection = create_inspection(lab_stay=cls.lab_stay, inspection_type=Inspection.InspectionType.PERIODIC)
        cls.inspection.assigned_employees.add(cls.employee)

    def test_completes_successful_periodic_inspection(self):
        start_inspection(self.inspection, actor=self.user)
        complete_inspection(self.inspection, result=Inspection.Result.PASSED, actor=self.user)
        self.inspection.refresh_from_db()
        self.equipment.refresh_from_db()
        self.lab_stay.refresh_from_db()

        self.assertEqual(self.inspection.status, Inspection.Status.COMPLETED)
        self.assertEqual(self.inspection.result, Inspection.Result.PASSED)
        self.assertIsNotNone(self.inspection.actual_end)

        expected_valid_until = (timezone.localdate(self.inspection.actual_end) + timedelta(days=30))

        self.assertEqual(self.inspection.valid_until, expected_valid_until)
        self.assertEqual(self.equipment.status, Equipment.Status.IN_SERVICE)
        self.assertTrue(self.lab_stay.has_completed_activity)
        self.assertTrue(self.inspection.history.filter(event_type=InspectionHistory.EventType.COMPLETED, actor=self.user).exists())
        self.assertEqual(Inspection.objects.filter(lab_stay__equipment=self.equipment, ).count(), 1)