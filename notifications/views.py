from django.core.exceptions import BadRequest, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import FormView
from core.forms import DashboardFilterForm
from customers.models import Customer, CustomerSite
from .forms import CustomerReminderForm
from .emails import build_customer_reminder_email, get_customer_reminder_recipients
from urllib.parse import urlencode
from django.contrib import messages
from django.urls import reverse
from django.utils.translation import gettext_lazy as translate
from .services import create_customer_reminder
from django.db.models import Count
from django.views.generic import ListView
from core.view_mixins import SearchMixin, PaginationMixin, StatusFilterMixin
from .models import CustomerReminder
from .choices import CustomerReminderStatus
from .selectors import get_customer_reminders
from django.views.generic import DetailView
from django.db.models import Prefetch

from .models import CustomerReminderItem


class CustomerReminderView(FormView):
    template_name = 'notifications/customer_reminder.html'
    form_class = CustomerReminderForm

    def dispatch(self, request, *args, **kwargs):
        self.customer = get_object_or_404(Customer, pk=kwargs['customer_id'], is_active=True)
        self.site = None
        site_id = kwargs.get('site_id')

        if site_id is not None:
            self.site = get_object_or_404(CustomerSite, pk=site_id, customer=self.customer, is_active=True)

        filter_form = DashboardFilterForm({'due_end_date': request.GET.get('due_end_date', '')})

        if not filter_form.is_valid():
            raise BadRequest('Invalid end date.')

        self.end_date = filter_form.cleaned_data['due_end_date']

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.update({'customer': self.customer, 'site': self.site, 'end_date': self.end_date})
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({'customer': self.customer, 'site': self.site, 'end_date': self.end_date})
        return context

    def form_valid(self, form):
        if self.request.POST.get('action') == 'confirm':
            return self.confirm_reminder(form)
        try:
            recipients = get_customer_reminder_recipients(
                customer=self.customer,
                send_to_customer=form.cleaned_data['send_to_customer'],
                contacts=form.cleaned_data['recipient_contacts'],
            )
        except ValidationError as exc:
            form.add_error(None, exc)
            return self.form_invalid(form)

        subject, body = build_customer_reminder_email(customer=self.customer, equipment=form.cleaned_data['equipment'])

        return self.render_to_response(self.get_context_data(form=form, preview_recipients=recipients, preview_subject=subject, preview_body=body))

    def confirm_reminder(self, form):
        try:
            create_customer_reminder(
                customer_id=self.customer.pk,
                site_id=self.site.pk if self.site is not None else None,
                equipment_ids=[item.pk for item in form.cleaned_data['equipment']],
                send_to_customer=form.cleaned_data['send_to_customer'],
                recipient_contact_ids=[contact.pk for contact in form.cleaned_data['recipient_contacts']],
                end_date=self.end_date,
                actor=self.request.user,
            )
        except ValidationError as exc:
            form.add_error(None, exc)
            return self.form_invalid(form)
        messages.success(self.request, translate('The reminder has been queued for sending.'))
        url = reverse('core:laboratory-dashboard')
        query = urlencode({'due_end_date': self.end_date.isoformat()})

        return redirect(f'{url}?{query}')


class CustomerReminderListView(SearchMixin, StatusFilterMixin, PaginationMixin, ListView):
    model = CustomerReminder
    template_name = 'notifications/customer_reminder_list.html'
    context_object_name = 'reminders'
    search_fields = (
        'customer__company_name__icontains',
        'customer__short_name__icontains',
        'site__name__icontains',
        'site__short_name__icontains',
    )
    status_field = 'delivery_status'
    status_choices = CustomerReminderStatus
    queryset = get_customer_reminders().defer('body').annotate(equipment_count=Count('items')).order_by('-created_at', '-pk')


class CustomerReminderDetailView(DetailView):
    model = CustomerReminder
    template_name = 'notifications/customer_reminder_detail.html'
    context_object_name = 'reminder'

    queryset = (get_customer_reminders()
        .prefetch_related(Prefetch(
            'items',
            queryset=CustomerReminderItem.objects.select_related('equipment', 'equipment__equipment_type')
            )
        )
    )