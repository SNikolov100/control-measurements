from django.contrib.auth.models import Group
from accounts.models import AppUser, Person
from employees.models import Employee
from core.models import Specialty
from customers.models import Customer, CustomerSite
from equipment.models import Equipment, EquipmentType, EquipmentLabStay
from inspections.models import Inspection


def create_person(
    *,
    first_name: str = 'Test',
    middle_name: str = 'Test',
    last_name: str = 'Person',
    email: str = '',
    phone: str = '0898123456',
    login_email_reserved: bool = False,
) -> Person:
    return Person.objects.create(
        first_name=first_name,
        middle_name=middle_name,
        last_name=last_name,
        email=email,
        phone=phone,
        login_email_reserved=login_email_reserved,
    )


def create_user(
    *,
    username: str,
    email: str,
    person: Person | None = None,
    password: str = 'TestPassword123!',
    registration_status: str = AppUser.RegistrationStatus.APPROVED,
    email_verified: bool = True,
    is_active: bool = True,
) -> AppUser:
    return AppUser.objects.create_user(
        username=username,
        email=email,
        person=person,
        password=password,
        registration_status=registration_status,
        email_verified=email_verified,
        is_active=is_active,
    )


def create_employee(*, person: Person, user: AppUser | None = None, is_active: bool = True) -> Employee:
    return Employee.objects.create(person=person, user=user, is_active=is_active)


def create_employee_user(*, username: str, role: str = 'Employee') -> tuple[AppUser, Employee]:
    email = f'{username}@example.com'
    person = create_person(last_name=role, email=email, login_email_reserved=True)
    user = create_user(username=username, email=email, person=person)
    employee = create_employee(person=person, user=user)
    user.groups.add(Group.objects.get(name=role))
    return user, employee


def create_superuser(*, username: str = 'test_admin', password: str = 'TestPassword123!') -> AppUser:
    return AppUser.objects.create_superuser(username=username, email=f'{username}@example.com', password=password)


def create_specialty(*, code: str = 'TEST', name: str = 'Test specialty') -> Specialty:
    return Specialty.objects.create(code=code, name=name)


def create_customer(*, company_name: str = 'Test customer', short_name: str = 'TC') -> Customer:
    return Customer.objects.create(company_name=company_name, short_name=short_name)


def create_customer_site(*, customer: Customer, name: str = 'Test site', short_name: str = 'TS') -> CustomerSite:
    return CustomerSite.objects.create(customer=customer, name=name, short_name=short_name)


def create_equipment_type(*, specialty: Specialty, name: str = 'Test equipment type', short_name: str = 'TEST') -> EquipmentType:
    return EquipmentType.objects.create(specialty=specialty, name=name, short_name=short_name)


def create_equipment(
    *,
    site: CustomerSite,
    equipment_type: EquipmentType,
    serial_number: str,
    interval_value: int = 12,
    interval_unit: str = EquipmentType.IntervalUnit.MONTHS,
    estimated_duration: int = 60,
    status: str = Equipment.Status.IN_SERVICE,
) -> Equipment:
    return Equipment.objects.create(
        customer_site=site,
        equipment_type=equipment_type,
        serial_number=serial_number,
        inspection_interval_value=interval_value,
        inspection_interval_unit=interval_unit,
        estimated_inspection_duration=estimated_duration,
        status=status,
    )


def create_lab_stay(*, equipment: Equipment, actor: AppUser) -> EquipmentLabStay:
    return EquipmentLabStay.objects.create(equipment=equipment, received_by=actor)


def create_inspection(
    *,
    lab_stay: EquipmentLabStay,
    inspection_type: str = Inspection.InspectionType.PERIODIC,
    previous_equipment_status: str = Equipment.Status.IN_SERVICE,
    estimated_duration: int = 60,
) -> Inspection:
    return Inspection.objects.create(
        lab_stay=lab_stay,
        inspection_type=inspection_type,
        previous_equipment_status=previous_equipment_status,
        estimated_duration=estimated_duration,
    )


def create_assigned_inspection(*, site: CustomerSite, equipment_type: EquipmentType, actor: AppUser, employee: Employee, serial_number: str) -> Inspection:
    equipment = create_equipment(site=site, equipment_type=equipment_type, serial_number=serial_number, status=Equipment.Status.WAITING_INSPECTION)
    lab_stay = create_lab_stay(equipment=equipment, actor=actor)
    inspection = create_inspection(lab_stay=lab_stay)
    inspection.assigned_employees.add(employee)
    return inspection