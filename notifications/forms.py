from django import forms
from django.utils.translation import gettext_lazy as translate
from customers.models import CustomerContact
from equipment.models import Equipment
from .selectors import get_reminder_contacts, get_reminder_equipment


class CustomerReminderForm(forms.Form):
    equipment = forms.ModelMultipleChoiceField(
        queryset=Equipment.objects.none(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'intake-checkbox'}),
        label=translate('Equipment'),
    )
    send_to_customer = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={'class': 'intake-checkbox'}),
        label=translate('Send to customer'),
    )
    recipient_contacts = forms.ModelMultipleChoiceField(
        queryset=CustomerContact.objects.none(),
        widget=forms.CheckboxSelectMultiple(attrs={'class': 'intake-checkbox'}),
        required=False,
        label=translate('Recipient contacts'),
    )

    def __init__(self, *args, customer, end_date, site=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.customer = customer
        self.site = site

        if site is not None and site.customer_id != customer.pk:
            raise ValueError('The site does not belong to the customer.')

        self.fields['equipment'].queryset = get_reminder_equipment(customer=customer, site=site, end_date=end_date)
        self.fields['recipient_contacts'].queryset = get_reminder_contacts(customer=customer, site=site)
        self.initial.setdefault('send_to_customer', bool(customer.email))

    def clean(self):
        cleaned_data = super().clean()
        send_to_customer = cleaned_data.get('send_to_customer')
        contacts = cleaned_data.get('recipient_contacts')

        if send_to_customer and not self.customer.email:
            self.add_error('send_to_customer', translate('The customer has no email address.'))

        elif not send_to_customer and contacts is not None and not contacts:
            raise forms.ValidationError(translate('Select at least one recipient.'))

        return cleaned_data