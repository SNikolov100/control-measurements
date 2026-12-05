from django.db.models import Count, Q, Prefetch
from equipment.models import EquipmentLabStay
from equipment.selectors import get_active_equipment_outside_lab, get_lab_stay_counts, get_due_equipment
from inspections.models import Inspection, InspectionHistory
from datetime import date, datetime, time, timedelta
from django.utils import timezone
from employees.models import Employee
from inspections.services import get_in_progress_inspections


def get_current_lab_summary(lab_stays: list[EquipmentLabStay]) -> dict[str, int]:
    activity_counts = (Inspection.objects
        .filter(lab_stay__handed_over_at__isnull=True)
        .aggregate(
            pending_activities=Count('pk', filter=Q(status=Inspection.Status.PENDING)),
            in_progress_activities=Count('pk', filter=Q(status=Inspection.Status.IN_PROGRESS)),
            interrupted_activities=Count('pk', filter=Q(status=Inspection.Status.INTERRUPTED)),
        )
    )

    return {**get_lab_stay_counts(lab_stays), **activity_counts}


def group_lab_stays_by_customer(lab_stays: list[EquipmentLabStay]) -> list[dict]:
    customers = {}
    for stay in lab_stays:
        site = stay.equipment.customer_site
        customer = site.customer
        customer_group = customers.setdefault(customer.pk, {'customer': customer, 'lab_stays': [], 'sites': {}})
        customer_group['lab_stays'].append(stay)
        site_group = customer_group['sites'].setdefault(site.pk, {'site': site, 'lab_stays': []})
        site_group['lab_stays'].append(stay)

    result = []

    for customer_group in customers.values():
        sites = []

        for site_group in customer_group['sites'].values():
            sites.append({
                'site': site_group['site'],
                'lab_stays': site_group['lab_stays'],
                'summary': get_lab_stay_counts(site_group['lab_stays']),
            })

        result.append({
            'customer': customer_group['customer'],
            'summary': get_lab_stay_counts(customer_group['lab_stays']),
            'sites': sites,
        })

    return result



def get_daily_inspection_events(selected_date: date):
    tz = timezone.get_default_timezone()
    day_start = datetime.combine(selected_date, time.min, tzinfo=tz)
    day_end = datetime.combine(selected_date + timedelta(days=1), time.min, tzinfo=tz)

    return InspectionHistory.objects.filter(changed_at__gte=day_start, changed_at__lt=day_end)


def get_daily_lab_summary(selected_date: date) -> dict[str, int]:
    tz = timezone.get_default_timezone()
    day_start = datetime.combine(selected_date, time.min, tzinfo=tz)
    day_end = datetime.combine(selected_date + timedelta(days=1), time.min, tzinfo=tz)
    received_filter = Q(received_at__gte=day_start, received_at__lt=day_end)
    handed_over_filter = Q(handed_over_at__gte=day_start, handed_over_at__lt=day_end)
    equipment_counts = (EquipmentLabStay.objects
        .filter(received_filter | handed_over_filter)
        .aggregate(
            received_equipment=Count('pk', filter=received_filter),
            handed_over_equipment=Count('pk',filter=handed_over_filter),
        )
    )
    activity_counts = (Inspection.objects
        .filter(
            status=Inspection.Status.COMPLETED,
            actual_end__gte=day_start,
            actual_end__lt=day_end,
        )
        .aggregate(
            completed_activities=Count('pk'),
            successful_activities=Count('pk', filter=Q(result=Inspection.Result.PASSED)),
            unsuccessful_activities=Count('pk', filter=Q(result=Inspection.Result.FAILED)),
        )
    )
    event_counts = (get_daily_inspection_events(selected_date).aggregate(
        started_activities=Count('inspection_id', filter=Q(event_type=InspectionHistory.EventType.STARTED), distinct=True),
        resumed_activities=Count('inspection_id', filter=Q(event_type=InspectionHistory.EventType.RESUMED), distinct=True),
        interrupted_activities=Count('inspection_id', filter=Q(event_type=InspectionHistory.EventType.INTERRUPTED), distinct=True),
        cancelled_activities=Count('inspection_id', filter=Q(event_type=InspectionHistory.EventType.CANCELLED), distinct=True),
    ))
    return {**equipment_counts, **activity_counts, **event_counts}


def get_inspection_due_overview(*, today: date, end_date: date) -> dict:
    if end_date < today:
        raise ValueError('End date cannot precede today.')
    customers = {}
    upcoming_count = 0
    overdue_count = 0

    for equipment in get_due_equipment(end_date):
        site = equipment.customer_site
        customer = site.customer
        customer_group = customers.setdefault(customer.pk, {'customer': customer, 'upcoming_count': 0, 'overdue_count': 0, 'sites': {}})
        site_group = customer_group['sites'].setdefault(site.pk, {'site': site, 'upcoming': [], 'overdue': []})

        if equipment.current_valid_until < today:
            site_group['overdue'].append(equipment)
            customer_group['overdue_count'] += 1
            overdue_count += 1
        else:
            site_group['upcoming'].append(equipment)
            customer_group['upcoming_count'] += 1
            upcoming_count += 1

    for customer_group in customers.values():
        customer_group['sites'] = list(customer_group['sites'].values())

    unknown_validity_count = get_active_equipment_outside_lab().filter(current_valid_until__isnull=True).count()
    return {
        'upcoming_count': upcoming_count,
        'overdue_count': overdue_count,
        'unknown_validity_count': unknown_validity_count,
        'customers': list(customers.values()),
    }

def get_employee_workload() -> dict:
    active_inspections = (get_in_progress_inspections().select_related('lab_stay__equipment', 'lab_stay__equipment__equipment_type'))
    employees = list(Employee.objects
        .filter(is_active=True)
        .select_related('person')
        .prefetch_related('specialties', Prefetch('inspections', queryset=active_inspections, to_attr='current_activities'))
    )
    available_employees = []
    busy_employees = []

    for employee in employees:
        if employee.current_activities:
            busy_employees.append(employee)
        else:
            available_employees.append(employee)

    return {
        'total_employees': len(employees),
        'available_count': len(available_employees),
        'busy_count': len(busy_employees),
        'available_employees': available_employees,
        'busy_employees': busy_employees,
    }


def get_daily_employee_summary(selected_date: date) -> list[dict]:
    event_fields = {
        InspectionHistory.EventType.STARTED: 'started_activities',
        InspectionHistory.EventType.RESUMED: 'resumed_activities',
        InspectionHistory.EventType.INTERRUPTED: 'interrupted_activities',
        InspectionHistory.EventType.COMPLETED: 'completed_activities',
    }
    employees = {employee.pk:
        {
            'employee_id': employee.pk,
            'employee_name': employee.full_name,
            **dict.fromkeys(event_fields.values(), 0),
        }
        for employee in Employee.objects.filter(is_active=True).select_related('person')
    }
    events = get_daily_inspection_events(selected_date).filter(event_type__in=event_fields.keys()).values_list('inspection_id', 'event_type', 'details')
    counted_events = set()

    for inspection_id, event_type, details in events:
        for employee in details.get('employees', []):
            employee_id = employee['id']
            statistics = employees.setdefault(employee_id,
                {
                    'employee_id': employee_id,
                    'employee_name': employee['name'],
                    **dict.fromkeys(event_fields.values(), 0),
                },
            )
            event_key = (employee_id, inspection_id, event_type)
            if event_key in counted_events:
                continue

            counted_events.add(event_key)
            statistics[event_fields[event_type]] += 1

    return sorted(employees.values(), key=lambda employee: employee['employee_name'].casefold())