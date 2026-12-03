from inspections.models import Inspection


INSPECTION_TYPES = {
    Inspection.InspectionType.PERIODIC,
    Inspection.InspectionType.EXTRAORDINARY,
}

VALIDITY_RENEWAL_TYPES = {
    Inspection.InspectionType.PERIODIC,
    Inspection.InspectionType.EXTRAORDINARY,
    Inspection.InspectionType.REINSPECTION,
}