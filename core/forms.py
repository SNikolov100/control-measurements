from django import forms
from .models import Specialty, CompanySettings, SystemSettings
from .base_forms import DeleteConfirmationForm
from django.utils.translation import gettext_lazy as translate
from datetime import date, timedelta
from django.utils import timezone
from .choices import Weekday

class SpecialtyBaseForm(forms.ModelForm):
    class Meta:
        model = Specialty
        fields = (
            'code',
            'name',
            'short_name',
            'description',
            'color',
            'sort_order',
            'is_active',
        )
        widgets = {
            "name": forms.TextInput(
                attrs={'placeholder': translate('For example: Electrical measurements')},
            ),
            'description': forms.Textarea(
                attrs={
                    'rows': 5,
                    'placeholder': translate('Describe the specialty and its typical applications.'),
                },
            ),
            "color": forms.TextInput(attrs={"type": "color"}),
            "sort_order": forms.NumberInput(
                attrs={
                    "min": 0,
                    "placeholder": translate("For example: 10"),
                },
            ),
        }
        help_texts = {
            "code": translate("Enter a unique code. It will be stored in uppercase."),
            "name": translate("Enter the full specialty name."),
            "short_name": translate("Enter a shorter name for lists and badges."),
            "description": translate("Optional additional information."),
            "color": translate("Select the color used for visual identification."),
            "sort_order": translate("Lower values are displayed first."),
            "is_active": translate("Inactive specialties remain visible but should not be used for new equipment types or employees."),
        }
        error_messages = {
            "code": {
                "required": translate("Enter a code for the specialty."),
                "unique": translate("A specialty with this code already exists."),
            },
            "name": {
                "required": translate("Enter the specialty name."),
                "unique": translate("A specialty with this name already exists."),
            },
            "color": {"required": translate("Select a color for the specialty.")},
            "sort_order": {"invalid": translate("Enter a valid non-negative sort order.")},
        }

class SpecialtyCreateForm(SpecialtyBaseForm):
    ...

class SpecialtyEditForm(SpecialtyBaseForm):
    ...

class SpecialtyDeleteForm(DeleteConfirmationForm):
    ...

class CompanySettingsForm(forms.ModelForm):
    class Meta:
        model = CompanySettings
        fields = (
            'company_name',
            'short_name',
            'country',
            'city',
            'address',
            'phone',
            'email',
            'notes',
        )
        widgets = {
            'phone': forms.TextInput(
                attrs={
                    'placeholder': translate('For example: +359 32 123 456'),
                    'autocomplete': 'tel',
                },
            ),
            'email': forms.EmailInput(
                attrs={
                    'placeholder': translate('For example: office@example.com'),
                    'autocomplete': 'email',
                },
            ),
            'notes': forms.Textarea(
                attrs={
                    'rows': 5,
                    'placeholder': translate('Add relevant information about the operating company.'),
                },
            ),
        }
        help_texts = {
            'company_name': translate('Enter the official name of the company operating the system.'),
            'short_name': translate('Enter a shorter name for lists, documents, and navigation.'),
            'country': translate('Leave empty to use Bulgaria.'),
            'city': translate("Enter the company's main city."),
            'address': translate("Enter the company's main address."),
            'phone': translate("Enter the company's main phone number."),
            'email': translate("Enter the company's main email address."),
            'notes': translate('Optional additional company information.'),
        }
        error_messages = {
            'company_name': {'required': translate('Enter the company name.')},
            'short_name': {'required': translate('Enter the company short name.')},
            'email': {'invalid': translate('Enter a valid company email address.')},
        }


class SystemSettingsForm(forms.ModelForm):
    daily_report_weekdays = forms.TypedMultipleChoiceField(
        choices=Weekday.choices,
        coerce=int,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label=translate('Report weekdays'),
    )
    class Meta:
        model = SystemSettings
        fields = (
            'default_calendar_period',
            'show_weekends',
            'workday_start',
            'workday_end',
            'warning_days_before_due',
            'critical_days_before_due',
            'show_overdue_alerts',
            'require_assigned_employee_before_start',
            'require_result_before_completion',
            'admin_notifications_enabled',
            'admin_notification_email',
            'daily_report_enabled',
            'daily_report_email',
            'daily_report_time',
            'daily_report_weekdays',
            'daily_report_due_days',
        )
        widgets = {
            'workday_start': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            "workday_end": forms.TimeInput(attrs={'type': 'time',}, format='%H:%M'),
            "warning_days_before_due": forms.NumberInput(attrs={'min': 0, 'placeholder': translate('For example: 14')}),
            "critical_days_before_due": forms.NumberInput(attrs={'min': 0, 'placeholder': translate('For example: 3')}),
            'daily_report_time': forms.TimeInput(attrs={'type': 'time'}, format='%H:%M'),
            'daily_report_due_days': forms.NumberInput(attrs={'min': 0}),
        }
        help_texts = {
            'default_calendar_period': translate('Select the default period displayed in the calendar.'),
            'show_weekends': translate('Include Saturday and Sunday in the calendar.'),
            'workday_start': translate('Select the normal start of the working day.'),
            'workday_end': translate('Select the normal end of the working day.'),
            'warning_days_before_due': translate('Number of days before a due date when a warning should be displayed.'),
            'critical_days_before_due': translate('Number of days before a due date when the warning becomes critical.'),
            'show_overdue_alerts': translate('Display alerts for overdue activities.'),
            'require_assigned_employee_before_start': translate('Prevent an activity from starting without an assigned employee.'),
            'require_result_before_completion': translate('Prevent an inspection from being completed without a result.'),
            'admin_notifications_enabled': translate('Notify the administrator about new registration and employee requests.'),
            'admin_notification_email': translate('Email address for administrator notifications.'),
            'daily_report_enabled': translate('Automatically generate and send laboratory reports.'),
            'daily_report_email': translate('Email address of the report recipient.'),
            'daily_report_time': translate('Select the time for generating the daily report.'),
            'daily_report_due_days': translate('Number of days to include in upcoming inspections.'),
        }
        error_messages = {
            'default_calendar_period': {'required': translate('Select the default calendar period.')},
            'workday_start': {
                'required': translate('Enter the start of the working day.'),
                'invalid': translate('Enter a valid workday start time.'),
            },
            'workday_end': {
                'required': translate('Enter the end of the working day.'),
                'invalid': translate('Enter a valid workday end time.'),
            },
            'warning_days_before_due': {
                'required': translate('Enter the warning period in days.'),
                'invalid': translate('Enter a valid non-negative number of days.'),
            },
            'critical_days_before_due': {
                'required': translate('Enter the critical period in days.'),
                'invalid': translate('Enter a valid non-negative number of days.'),
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['workday_start'].input_formats = ['%H:%M']
        self.fields['workday_end'].input_formats = ['%H:%M']
        self.fields['daily_report_time'].input_formats = ['%H:%M']


class DashboardFilterForm(forms.Form):
    report_date = forms.DateField(
        required=False,
        label=translate('Report date'),
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
    )
    due_end_date = forms.DateField(
        required=False,
        label=translate('Valid until'),
        widget=forms.DateInput(format='%Y-%m-%d', attrs={'type': 'date'}),
    )

    def __init__(self, *args, today: date | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.today = today if today is not None else timezone.localdate()
        self.default_due_end_date = self.today + timedelta(days=14)
        self.initial.setdefault('report_date', self.today)
        self.initial.setdefault('due_end_date', self.default_due_end_date)
        self.fields['report_date'].widget.attrs['max'] = self.today.isoformat()
        self.fields['due_end_date'].widget.attrs['min'] = self.today.isoformat()

    def clean_report_date(self):
        report_date = self.cleaned_data['report_date'] or self.today

        if report_date > self.today:
            raise forms.ValidationError(translate('Report date cannot be in the future.'))

        return report_date

    def clean_due_end_date(self):
        due_end_date = self.cleaned_data['due_end_date'] or self.default_due_end_date

        if due_end_date < self.today:
            raise forms.ValidationError(translate('End date cannot precede today.'))

        return due_end_date