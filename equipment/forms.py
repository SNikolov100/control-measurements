from django import forms
from .models import Equipment, EquipmentType, EquipmentLabStay
from core.base_forms import DeleteConfirmationForm
from django.utils.translation import gettext_lazy as translate
from customers.models import Customer, CustomerSite, CustomerContact
from .selectors import get_intake_equipment, filter_intake_eligible, is_ready_for_handover, get_handover_lab_stays
from inspections.models import Inspection
from inspections.services import get_allowed_inspection_types
from django.forms import BaseFormSet, formset_factory


class EquipmentTypeBaseForm(forms.ModelForm):
    class Meta:
        model = EquipmentType
        fields = (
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
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': translate('For example: Digital thermometer')},),
            'description': forms.Textarea(
                attrs={
                    'rows': 5,
                    'placeholder': translate('Describe the equipment type and its typical application.'),
                },
            ),
            'image': forms.ClearableFileInput(
                attrs={'accept': 'image/jpeg,image/png,image/webp'}
            ),
            'default_interval_value': forms.NumberInput(
                attrs={
                    'min': 1,
                    'placeholder': translate('For example: 12'),
                },
            ),
            'default_inspection_duration': forms.NumberInput(
                attrs={
                    'min': 1,
                    'placeholder': translate('For example: 60'),
                },
            ),
        }
        help_texts = {
            'name': translate('Enter the full name of the equipment type.'),
            'short_name': translate('Enter a shorter name for registers and activities.'),
            'specialty': translate('Select the specialty required for this type of equipment.'),
            'description': translate('Optional description of the equipment type.'),
            'image': translate('Upload a JPEG, PNG, or WebP image up to 5 MB. This image will be used for equipment without an individual image.'),
            'default_interval_value': translate('Default interval used when registering equipment of this type.'),
            'default_interval_unit': translate('Select the unit for the default inspection interval.'),
            'default_inspection_duration': translate('Default estimated activity duration in minutes.'),
            'is_active': translate('Inactive equipment types remain visible but should not be used for new equipment registrations.'),
        }
        error_messages = {
            'name': {
                'required': translate('Enter the equipment-type name.'),
                'unique': translate('An equipment type with this name already exists.'),
            },
            'short_name': {
                'required': translate('Enter a short name for the equipment type.'),
                'unique': translate('An equipment type with this short name already exists.'),
            },
            'specialty': {'required': translate('Select the required specialty.')},
            'image': {'invalid_image': translate('Upload a valid JPEG, PNG, or WebP image.')},
            'default_interval_value': {
                'required': translate('Enter the default inspection interval.'),
                'invalid': translate('Enter a valid default inspection interval.'),
            },
            'default_interval_unit': {'required': translate('Select the default interval unit.'),},
            'default_inspection_duration': {
                'required': translate('Enter the default activity duration.'),
                'invalid': translate('Enter a valid duration in minutes.'),
            },
        }

class EquipmentTypeCreateForm(EquipmentTypeBaseForm):
    ...

class EquipmentTypeEditForm(EquipmentTypeBaseForm):
    ...

class EquipmentTypeDeleteForm(DeleteConfirmationForm):
    ...

class EquipmentBaseForm(forms.ModelForm):
    class Meta:
        model = Equipment
        fields = (
            'customer_site',
            'equipment_type',
            'model_name',
            'serial_number',
            'inventory_number',
            'image',
            'inspection_interval_value',
            'inspection_interval_unit',
            'estimated_inspection_duration',
            'notes',
        )
        widgets = {
            'model_name': forms.TextInput(attrs={'placeholder': translate('For example: Model 100')}),
            'serial_number': forms.TextInput(attrs={'placeholder': translate('For example: SN-2026-001')}),
            'inventory_number': forms.TextInput(attrs={'placeholder': translate('For example: INV-001')}),
            'image': forms.ClearableFileInput(attrs={'accept': 'image/jpeg,image/png,image/webp'}),
            'inspection_interval_value': forms.NumberInput(
                attrs={
                    'min': 1,
                    'placeholder': translate('Leave empty to use the equipment-type default'),
                }
            ),
            'estimated_inspection_duration': forms.NumberInput(
                attrs={
                    'min': 1,
                    'placeholder': translate('Leave empty to use the equipment-type default'),
                },
            ),
            'notes': forms.Textarea(
                attrs={
                    'rows': 5,
                    'placeholder': translate('Add relevant information about the equipment.'),
                },
            ),
        }
        help_texts = {
            'customer_site': translate('Select the customer site to which the equipment belongs.'),
            'equipment_type': translate('Select the equipment type and specialty.'),
            'model_name': translate('Enter the manufacturer model when available.'),
            'serial_number': translate('Enter the unique manufacturer serial number.'),
            'inventory_number': translate('Enter an internal inventory number when available.'),
            'image': translate('Upload a JPEG, PNG, or WebP image up to 5 MB. The image is optional.'),
            'inspection_interval_value': translate('Leave empty to use the default value from the equipment type.'),
            'inspection_interval_unit': translate('Leave empty to use the default unit from the equipment type.'),
            'estimated_inspection_duration': translate('Leave empty to use the default duration from the equipment type.'),
            'notes': translate('Optional additional information.'),
        }
        error_messages = {
            'customer_site': {'required': translate('Select the customer site.')},
            'equipment_type': {'required': translate('Select the equipment type.')},
            'serial_number': {
                'required': translate('Enter the equipment serial number.'),
                'unique': translate('Equipment with this serial number already exists.'),
            },
            'inventory_number': {'unique': translate('Equipment with this inventory number already exists.')},
            'image': {'invalid_image': translate('Upload a valid JPEG, PNG, or WebP image.')},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        default_fields = (
            'inspection_interval_value',
            'inspection_interval_unit',
            'estimated_inspection_duration',
        )
        for field_name in default_fields:
            self.fields[field_name].required = False

    def clean(self):
        cleaned_data = super().clean()
        equipment_type = cleaned_data.get('equipment_type')

        if equipment_type is None and self.instance.pk:
            equipment_type = self.instance.equipment_type

        if equipment_type is None :
            return cleaned_data

        if not cleaned_data.get('inspection_interval_value'):
            cleaned_data['inspection_interval_value'] = equipment_type.default_interval_value

        if not cleaned_data.get('inspection_interval_unit'):
            cleaned_data['inspection_interval_unit'] = equipment_type.default_interval_unit

        if not cleaned_data.get('estimated_inspection_duration'):
            cleaned_data['estimated_inspection_duration'] = equipment_type.default_inspection_duration

        return cleaned_data


class EquipmentCreateForm(EquipmentBaseForm):
    ...

class EquipmentEditForm(EquipmentBaseForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields.pop('customer_site', None)
        self.fields.pop('equipment_type', None)


class CustomerSiteEquipmentCreateForm(EquipmentCreateForm):
    def __init__(self, *args, **kwargs):
        customer_site = kwargs.pop('customer_site', None)
        super().__init__(*args, **kwargs)

        self.fields.pop('customer_site', None)

        if customer_site is not None:
            self.instance.customer_site = customer_site

class IntakeCustomerForm(forms.Form):
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.filter(is_active=True, sites__is_active=True).distinct(),
        label=translate('Customer'),
        empty_label=translate('Select a customer'),
    )


class IntakeCustomerSiteForm(forms.Form):
    customer_site = forms.ModelChoiceField(
        queryset=CustomerSite.objects.none(),
        label=translate('Customer site'),
        empty_label=translate('Select a customer site'),
    )

    def __init__(self, *args, customer, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['customer_site'].queryset = (
            CustomerSite.objects
                .filter(customer=customer, customer__is_active=True, is_active=True)
                .select_related('customer')
        )


class IntakeEquipmentSelectionForm(forms.Form):
    equipment_ids = forms.ModelMultipleChoiceField(
        queryset=Equipment.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        label=translate('Equipment'),
        required=True,
    )

    def __init__(self, *args, customer_site_id, **kwargs):
        super().__init__(*args, **kwargs)
        queryset = get_intake_equipment(customer_site_id=customer_site_id)
        self.fields['equipment_ids'].queryset = filter_intake_eligible(queryset)


class IntakeActivityForm(forms.Form):
    equipment_id = forms.IntegerField(
        widget=forms.HiddenInput,
    )
    inspection_type = forms.ChoiceField(
        choices=(),
        label=translate('Activity'),
    )
    stay_notes = forms.CharField(
        required=False,
        label=translate('Individual intake notes'),
        widget=forms.Textarea(attrs={'rows': 2}),
    )
    inspection_notes = forms.CharField(
        required=False,
        label=translate('Activity notes'),
        widget=forms.Textarea(attrs={'rows': 3}),
    )

    def __init__(self, *args, equipment: Equipment, **kwargs):
        super().__init__(*args, **kwargs)
        self.equipment = equipment
        self.initial['equipment_id'] = equipment.pk
        allowed_types = get_allowed_inspection_types(equipment)
        self.fields['inspection_type'].choices = [
            ('', translate('Select activity')),
            *[choice for choice in Inspection.InspectionType.choices if choice[0] in allowed_types],
        ]

    def clean_equipment_id(self):
        equipment_id = self.cleaned_data['equipment_id']
        if equipment_id != self.equipment.pk:
            raise forms.ValidationError(translate('Invalid equipment selection.'))
        return equipment_id

    def clean(self):
        cleaned_data = super().clean()
        inspection_type = cleaned_data.get('inspection_type')
        inspection_notes = cleaned_data.get('inspection_notes', '')

        if inspection_type == Inspection.InspectionType.REPAIR and not inspection_notes.strip():
            self.add_error('inspection_notes', translate('Describe the fault or the reason for opening the repair activity.'))

        return cleaned_data


class BaseIntakeActivityFormSet(BaseFormSet):
    def __init__(self, *args, equipment_items, **kwargs):
        self.equipment_items = tuple(equipment_items)

        if not self.equipment_items:
            raise ValueError('Intake formset requires selected equipment.')

        kwargs.setdefault('initial', [{'equipment_id': equipment.pk} for equipment in self.equipment_items])
        super().__init__(*args, **kwargs)

    def get_form_kwargs(self, index):
        kwargs = super().get_form_kwargs(index)
        if index is None:
            kwargs['equipment'] = self.equipment_items[0]
        else:
            kwargs['equipment'] = self.equipment_items[index]
        return kwargs

    def total_form_count(self):
        return len(self.equipment_items)

    def initial_form_count(self):
        return len(self.equipment_items)

    def clean(self):
        super().clean()
        if not self.management_form.is_valid():
            return

        expected_count = len(self.equipment_items)
        management_data = self.management_form.cleaned_data

        if management_data['TOTAL_FORMS'] != expected_count or management_data['INITIAL_FORMS'] != expected_count:
            raise forms.ValidationError(translate('The submitted forms do not match the selected equipment.'))

IntakeActivityFormSet = formset_factory(IntakeActivityForm, formset=BaseIntakeActivityFormSet, extra=0)


class IntakeCommonNotesForm(forms.Form):
    intake_contact = forms.ModelChoiceField(
        queryset=CustomerContact.objects.none(),
        required=False,
        label=translate('Delivered by'),
        empty_label=translate('Select responsible contact'),
    )
    common_notes = forms.CharField(
        required=False,
        label=translate('Common intake notes'),
        widget=forms.Textarea(attrs={'rows': 3}),
        help_text=translate('These notes apply to all selected equipment.'),
    )

    def __init__(self, *args, customer_site, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['intake_contact'].queryset = (CustomerContact.objects
            .filter(site=customer_site, is_active=True)
            .select_related('site__customer')
            .order_by('-is_primary', 'full_name')
        )


class IntakeBulkActivityForm(forms.Form):
    inspection_type = forms.ChoiceField(
        choices=(),
        label=translate('Bulk activity'),
    )

    def __init__(self, *args, equipment_items, **kwargs):
        super().__init__(*args, **kwargs)
        allowed_types = set()
        for equipment in equipment_items:
            allowed_types.update(get_allowed_inspection_types(equipment))

        self.fields['inspection_type'].choices = [
            ('', translate('Select activity')),
            *[choice for choice in Inspection.InspectionType.choices if choice[0] in allowed_types],
        ]


class HandoverEquipmentSelectionForm(forms.Form):
    lab_stays = forms.ModelMultipleChoiceField(
        queryset=EquipmentLabStay.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        label=translate('Select equipment'),
    )

    def __init__(self, *args, customer_site, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['lab_stays'].queryset = get_handover_lab_stays(customer_site_id=customer_site.pk).filter(has_active_activity=False)


class HandoverCommonForm(forms.Form):
    handover_contact = forms.ModelChoiceField(
        queryset=CustomerContact.objects.none(),
        required=True,
        label=translate('Handover to'),
        empty_label=translate('Select responsible contact'),
    )
    handover_notes = forms.CharField(
        required=False,
        label=translate('Handover notes'),
        widget=forms.Textarea(attrs={'rows': 3}),
        help_text=translate('These notes apply to all selected equipment.'),
    )

    def __init__(self, *args, customer_site, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['handover_contact'].queryset = (CustomerContact.objects
            .filter(site=customer_site, is_active=True)
            .select_related('site__customer')
            .order_by('-is_primary', 'full_name')
        )


class HandoverItemForm(forms.Form):
    lab_stay_id = forms.IntegerField(
        widget=forms.HiddenInput,
    )
    handover_reason = forms.CharField(
        required=False,
        label=translate('Handover reason'),
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Enter handover reason'}),
        error_messages={'required': translate('A reason is required when the equipment is not ready for handover.')},
    )

    def __init__(self, *args, lab_stay: EquipmentLabStay, **kwargs):
        super().__init__(*args, **kwargs)
        self.lab_stay = lab_stay
        self.initial['lab_stay_id'] = lab_stay.pk
        self.ready_for_handover = is_ready_for_handover(lab_stay)
        self.fields['handover_reason'].required = not self.ready_for_handover

    def clean_lab_stay_id(self):
        lab_stay_id = self.cleaned_data['lab_stay_id']
        if lab_stay_id != self.lab_stay.pk:
            raise forms.ValidationError(translate('Invalid equipment lab stay selection.'))

        return lab_stay_id


class BaseHandoverItemFormSet(BaseFormSet):
    def __init__(self, *args, lab_stays, **kwargs):
        self.lab_stays = tuple(lab_stays)
        if not self.lab_stays:
            raise ValueError('Handover formset requires selected lab stays.')

        kwargs.setdefault('initial', [{'lab_stay_id': stay.pk} for stay in self.lab_stays])
        super().__init__(*args, **kwargs)

    def get_form_kwargs(self, index):
        kwargs = super().get_form_kwargs(index)
        if index is None:
            kwargs['lab_stay'] = self.lab_stays[0]
        else:
            kwargs['lab_stay'] = self.lab_stays[index]

        return kwargs

    def total_form_count(self):
        return len(self.lab_stays)

    def initial_form_count(self):
        return len(self.lab_stays)

    def clean(self):
        super().clean()
        if not self.management_form.is_valid():
            return

        expected_count = len(self.lab_stays)
        management_data = self.management_form.cleaned_data

        if management_data['TOTAL_FORMS'] != expected_count or management_data['INITIAL_FORMS'] != expected_count:
            raise forms.ValidationError(translate('The submitted forms do not match the selected equipment.'))


HandoverItemFormSet = formset_factory(HandoverItemForm, formset=BaseHandoverItemFormSet, extra=0)