from core.view_mixins import PermissionAwareSuccessMixin, ReturnToSourceMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DetailView, DeleteView
from .forms import (
    CustomerCreateForm, CustomerEditForm,
    CustomerSiteCreateForm, CustomerSiteEditForm,
    CustomerContactCreateForm, CustomerContactEditForm, CustomerContactDeleteForm,
)
from .models import Customer, CustomerSite, CustomerContact
from equipment.forms import CustomerSiteEquipmentCreateForm
from equipment.models import Equipment
from core.view_mixins import ConfirmedDeleteMixin, PaginationMixin, SearchMixin
from .view_mixins import CustomerParentMixin, CustomerSiteParentMixin
from equipment.view_mixins import EquipmentRegistrationMixin
from django.utils.translation import gettext_lazy as translate
from django.db.models import Prefetch
from equipment.selectors import with_open_lab_stay, with_open_activity
from .selectors import with_contact_usage



class CustomerListView(SearchMixin, PaginationMixin, ListView):
    model = Customer
    template_name = 'customer/customer_list.html'
    context_object_name = 'customers'

    search_fields = (
        'company_name__icontains',
        'short_name__icontains',
        'country__icontains',
        'city__icontains',
        'address__icontains',
        'phone__icontains',
        'email__icontains',
        'sites__name__icontains',
        'sites__short_name__icontains',
    )
    search_distinct = True

class CustomerCreateView(PermissionAwareSuccessMixin, CreateView):
    model = Customer
    form_class = CustomerCreateForm
    template_name = 'customer/customer_create.html'
    success_url = reverse_lazy('customers:list')

class CustomerEditView(PermissionAwareSuccessMixin, UpdateView):
    model = Customer
    form_class = CustomerEditForm
    template_name = 'customer/customer_edit.html'
    context_object_name = 'customer'
    slug_field = 'slug'
    slug_url_kwarg = 'customer_slug'
    success_url = reverse_lazy('customers:list')

class CustomerDetailView(DetailView):
    model = Customer
    template_name = 'customer/customer_detail.html'
    context_object_name = 'customer'
    slug_field = 'slug'
    slug_url_kwarg = 'customer_slug'

    def get_queryset(self):
        return super().get_queryset().prefetch_related('sites')

class CustomerSiteCreateView(PermissionAwareSuccessMixin, CustomerParentMixin, CreateView):
    model = CustomerSite
    form_class = CustomerSiteCreateForm
    template_name = 'customer/customer_site_create.html'

    def form_valid(self, form):
        form.instance.customer = self.customer
        return super().form_valid(form)

class CustomerSiteEditView(PermissionAwareSuccessMixin, CustomerParentMixin, UpdateView):
    model = CustomerSite
    form_class = CustomerSiteEditForm
    template_name = 'customer/customer_site_edit.html'
    context_object_name = 'site'
    slug_field = 'slug'
    slug_url_kwarg = 'site_slug'

    def get_queryset(self):
        return super().get_queryset().filter(customer=self.customer)

class CustomerSiteDetailView(CustomerParentMixin, DetailView):
    model = CustomerSite
    template_name = 'customer/customer_site_detail.html'
    context_object_name = 'site'
    slug_field = 'slug'
    slug_url_kwarg = 'site_slug'

    def get_queryset(self):
        equipment_queryset = with_open_lab_stay(Equipment.objects.select_related('equipment_type', 'equipment_type__specialty'))
        equipment_queryset = with_open_activity(equipment_queryset)
        contacts_queryset = with_contact_usage(CustomerContact.objects.all())

        return (super().get_queryset()
            .filter(customer=self.customer)
            .select_related('customer')
            .prefetch_related(
                Prefetch('contacts', queryset=contacts_queryset),
                Prefetch('equipment_items', queryset=equipment_queryset),
            )
        )


class CustomerContactCreateView(PermissionAwareSuccessMixin, CustomerSiteParentMixin, CreateView):
    model = CustomerContact
    form_class = CustomerContactCreateForm
    template_name = 'customer/customer_contact_create.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['site'] = self.site
        return kwargs

    def form_valid(self, form):
        form.instance.site = self.site
        return super().form_valid(form)

class CustomerContactEditView(PermissionAwareSuccessMixin, CustomerSiteParentMixin, UpdateView):
    model = CustomerContact
    form_class = CustomerContactEditForm
    template_name = 'customer/customer_contact_edit.html'
    context_object_name = 'contact'

    def get_queryset(self):
        return super().get_queryset().filter(site=self.site)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['site'] = self.site
        return kwargs

class CustomerContactDetailView(CustomerSiteParentMixin, ConfirmedDeleteMixin, DetailView):
    model = CustomerContact
    template_name = 'customer/customer_contact_detail.html'
    context_object_name = 'contact'

    def get_queryset(self):
        queryset = super().get_queryset().filter(site=self.site).select_related('site', 'site__customer')
        return with_contact_usage(queryset)

class CustomerContactDeleteView(PermissionAwareSuccessMixin, CustomerSiteParentMixin, ConfirmedDeleteMixin, DeleteView):
    model = CustomerContact
    form_class = CustomerContactDeleteForm
    template_name = 'customer/customer_contact_delete.html'
    context_object_name = 'contact'
    deletion_error_message = (
        translate('This contact cannot be deleted because it is used by one or more activities or laboratory stays. Deactivate the contact instead.')
    )

    def get_queryset(self):
        return super().get_queryset().filter(site=self.site)

    def is_deletion_blocked(self):
        return with_contact_usage(CustomerContact.objects.filter(pk=self.object.pk)).filter(is_used=True).exists()




class CustomerSiteEquipmentCreateView(ReturnToSourceMixin, CustomerSiteParentMixin, EquipmentRegistrationMixin, CreateView):
    model = Equipment
    form_class = CustomerSiteEquipmentCreateForm
    template_name = 'customer/customer_site_equipment_create.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['customer_site'] = self.site
        return kwargs

    def form_valid(self, form):
        form.instance.customer_site = self.site
        return super().form_valid(form)
