from django.db import migrations
from django.db.models import Exists, OuterRef


def populate_has_completed_activity(apps, schema_editor):
    EquipmentLabStay = apps.get_model('equipment', 'EquipmentLabStay')
    Inspection = apps.get_model('inspections', 'Inspection')
    db_alias = schema_editor.connection.alias
    completed_activities = Inspection.objects.using(db_alias).filter(lab_stay_id=OuterRef('pk'), status='completed')
    EquipmentLabStay.objects.using(db_alias).update(has_completed_activity=Exists(completed_activities))


class Migration(migrations.Migration):
    dependencies = [('equipment', '0006_equipmentlabstay_has_completed_activity'), ('inspections', '0007_alter_inspection_lab_stay')]
    operations = [migrations.RunPython(populate_has_completed_activity, reverse_code=migrations.RunPython.noop)]