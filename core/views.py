from core.view_mixins import PermissionAwareSuccessMixin
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, DeleteView, FormView, ListView, TemplateView
from .forms import (SpecialtyCreateForm, SpecialtyEditForm, SpecialtyDeleteForm, CompanySettingsForm,
    SystemSettingsForm, DashboardFilterForm)
from .models import Specialty, CompanySettings, SystemSettings
from .view_mixins import SingleRecordFormViewMixin, ConfirmedDeleteMixin, PaginationMixin, SearchMixin
from accounts.access import get_access_state
from django.utils.translation import gettext_lazy as translate
from django.contrib.auth.mixins import UserPassesTestMixin
from django.utils import timezone
from accounts.permissions import can_access_view
from equipment.selectors import get_current_lab_stays
from .selectors import get_current_lab_summary, group_lab_stays_by_customer, get_daily_lab_summary, get_inspection_due_overview, get_employee_workload

def home(request: HttpRequest) -> HttpResponse:
    access_state = get_access_state(request.user)

    if can_access_view(request.user, 'core:laboratory-dashboard', access_state=access_state):
        return redirect('core:laboratory-dashboard')

    if can_access_view(request.user, 'inspections:list', access_state=access_state):
        return redirect('inspections:list')

    return render(request, 'core/home.html')


class LaboratoryDashboardView(UserPassesTestMixin, TemplateView):
    template_name = 'core/laboratory_dashboard.html'

    def test_func(self):
        return can_access_view(self.request.user, 'core:laboratory-dashboard', self.request.method)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        form = DashboardFilterForm(self.request.GET or None, today=today)
        cleaned_data = {}

        if form.is_bound:
            form.is_valid()
            cleaned_data = form.cleaned_data

        report_date = cleaned_data.get('report_date', today)
        due_end_date = cleaned_data.get('due_end_date', form.default_due_end_date)
        lab_stays = get_current_lab_stays()

        context.update({
            'filter_form': form,
            'today': today,
            'report_date': report_date,
            'due_end_date': due_end_date,
            'current_summary': get_current_lab_summary(lab_stays),
            'customer_groups': group_lab_stays_by_customer(lab_stays),
            'daily_summary': get_daily_lab_summary( report_date),
            'due_overview': get_inspection_due_overview(today=today, end_date=due_end_date),
            'employee_workload': get_employee_workload(),
        })

        return context

class SpecialtyListView(SearchMixin, PaginationMixin, ListView):
    model = Specialty
    template_name = 'core/specialty_list.html'
    context_object_name = 'specialties'
    search_fields = ('code__icontains', 'name__icontains', 'short_name__icontains')

class SpecialtyCreateView(PermissionAwareSuccessMixin, CreateView):
    model = Specialty
    form_class = SpecialtyCreateForm
    template_name = 'core/specialty_create.html'
    success_url = reverse_lazy('core:specialty-list')

class SpecialtyEditView(PermissionAwareSuccessMixin, UpdateView):
    model = Specialty
    form_class = SpecialtyEditForm
    template_name = 'core/specialty_edit.html'
    context_object_name = 'specialty'
    success_url = reverse_lazy('core:specialty-list')

class SpecialtyDeleteView(PermissionAwareSuccessMixin, ConfirmedDeleteMixin, DeleteView):
    model = Specialty
    form_class = SpecialtyDeleteForm
    context_object_name = 'specialty'
    template_name = 'core/specialty_delete.html'
    success_url = reverse_lazy('core:specialty-list')
    deletion_error_message = translate('This specialty cannot be deleted because it is currently in use. Deactivate it instead.')

    def is_deletion_blocked(self):
        return self.object.equipment_types.exists() or self.object.employees.exists()

class CompanySettingsView(PermissionAwareSuccessMixin, SingleRecordFormViewMixin, FormView):
    model = CompanySettings
    form_class = CompanySettingsForm
    template_name = 'core/company_settings.html'
    success_url = reverse_lazy('core:home')

class SystemSettingsView(PermissionAwareSuccessMixin, SingleRecordFormViewMixin, FormView):
    model = SystemSettings
    form_class = SystemSettingsForm
    template_name = 'core/system_settings.html'
    success_url = reverse_lazy('core:home')
