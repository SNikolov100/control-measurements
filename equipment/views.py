from core.view_mixins import PermissionAwareSuccessMixin
from django.views.generic import CreateView, UpdateView, DeleteView, ListView, DetailView

from inspections.models import Inspection
from .forms import (EquipmentTypeEditForm, EquipmentTypeCreateForm, EquipmentTypeDeleteForm,CustomerSiteEquipmentCreateForm,
                    IntakeActivityFormSet, EquipmentCreateForm, EquipmentEditForm, IntakeCustomerForm,
                    IntakeCustomerSiteForm, IntakeEquipmentSelectionForm, IntakeCommonNotesForm, IntakeBulkActivityForm)
from .models import Equipment, EquipmentType
from django.urls import reverse_lazy, reverse
from core.view_mixins import ConfirmedDeleteMixin, PaginationMixin, SearchMixin, StatusFilterMixin
from .view_mixins import EquipmentRegistrationMixin
from django.utils.translation import gettext_lazy as translate
from .selectors import with_current_validity, with_open_lab_stay, with_open_activity, get_intake_equipment, filter_intake_eligible
from django.shortcuts import redirect, get_object_or_404
from django.views.generic import FormView
from customers.models import Customer, CustomerSite
from inspections.services import get_allowed_inspection_types
from django.contrib import messages
from django.views.generic import TemplateView
from django.http import HttpResponseBadRequest
from dataclasses import asdict
from .services import IntakeItem, receive_equipment_batch
from django.core.exceptions import PermissionDenied
from django.core.exceptions import ValidationError
from django.utils.dateparse import parse_datetime


class EquipmentTypeListView(SearchMixin, PaginationMixin, ListView):
    model = EquipmentType
    template_name = 'equipment/equipment_type_list.html'
    context_object_name = 'equipment_types'

    search_fields = (
        'name__icontains',
        'short_name__icontains',
        'specialty__code__icontains',
        'specialty__name__icontains',
        'specialty__short_name__icontains',
    )

    def get_queryset(self):
        return super().get_queryset().select_related('specialty')

class EquipmentTypeCreateView(PermissionAwareSuccessMixin, CreateView):
    model = EquipmentType
    form_class = EquipmentTypeCreateForm
    template_name = 'equipment/equipment_type_create.html'
    success_url = reverse_lazy('equipment:types-list')

class EquipmentTypeEditView(PermissionAwareSuccessMixin, UpdateView):
    model = EquipmentType
    form_class = EquipmentTypeEditForm
    template_name = 'equipment/equipment_type_edit.html'
    context_object_name = "equipment_type"
    success_url = reverse_lazy('equipment:types-list')

class EquipmentTypeDeleteView(PermissionAwareSuccessMixin, ConfirmedDeleteMixin, DeleteView):
    model = EquipmentType
    form_class = EquipmentTypeDeleteForm
    context_object_name = 'equipment_type'
    template_name = 'equipment/equipment_type_delete.html'
    success_url = reverse_lazy('equipment:types-list')
    deletion_error_message = (
        translate('This equipment type cannot be deleted because concrete equipment items use it. Deactivate the equipment type instead.')
    )

    def is_deletion_blocked(self):
        return self.object.equipment_items.exists()

class EquipmentListView(StatusFilterMixin, SearchMixin, PaginationMixin, ListView):
    model = Equipment
    template_name = 'equipment/equipment_list.html'
    context_object_name = 'equipment_items'
    status_choices = Equipment.Status
    new_activity_filter = 'new_activity'
    search_fields = (
        'serial_number__icontains',
        'inventory_number__icontains',
        'model_name__icontains',
        'equipment_type__name__icontains',
        'equipment_type__short_name__icontains',
        'equipment_type__specialty__code__icontains',
        'equipment_type__specialty__name__icontains',
        'equipment_type__specialty__short_name__icontains',
        'customer_site__customer__company_name__icontains',
        'customer_site__customer__short_name__icontains',
        'customer_site__name__icontains',
        'customer_site__short_name__icontains',
        'notes__icontains',
    )

    def get_status_filters(self):
        filters = super().get_status_filters()
        filters.append({'value': self.new_activity_filter, 'label': translate('New activity')})
        return filters

    def filter_by_status(self, queryset, status):
        if status == self.new_activity_filter:
            queryset = with_open_lab_stay(queryset)
            queryset = with_open_activity(queryset)

            return queryset.filter(
                has_open_lab_stay=True,
                has_open_activity=False,
                status__in=(Equipment.Status.IN_SERVICE, Equipment.Status.UNDER_REPAIR, Equipment.Status.WAITING_REINSPECTION),
            )
        return super().filter_by_status(queryset, status)

    def get_queryset(self):
        queryset = super().get_queryset().select_related(
                'customer_site',
                'customer_site__customer',
                'equipment_type',
                'equipment_type__specialty',
                )
        queryset = with_current_validity(queryset)
        queryset = with_open_activity(queryset)
        return with_open_lab_stay(queryset)

class EquipmentCreateView(PermissionAwareSuccessMixin, EquipmentRegistrationMixin, CreateView):
    model = Equipment
    form_class = EquipmentCreateForm
    template_name = 'equipment/equipment_create.html'
    success_url = reverse_lazy('equipment:list')

class EquipmentEditView(PermissionAwareSuccessMixin, UpdateView):
    model = Equipment
    form_class = EquipmentEditForm
    context_object_name = 'equipment'
    template_name = 'equipment/equipment_edit.html'
    slug_field = 'slug'
    slug_url_kwarg = 'equipment_slug'

    def get_preferred_success_url(self):
        customer_site = self.object.customer_site
        return reverse('customers:site-details',kwargs={
                'customer_slug': customer_site.customer.slug,
                'site_slug': customer_site.slug,
            },
        )

class EquipmentDetailView(DetailView):
    model = Equipment
    template_name = 'equipment/equipment_detail.html'
    context_object_name = 'equipment'
    slug_field = 'slug'
    slug_url_kwarg = 'equipment_slug'

    def get_queryset(self):
        queryset = (super().get_queryset()
            .select_related(
                'customer_site',
                'customer_site__customer',
                'equipment_type',
                'equipment_type__specialty',
            )
            .prefetch_related('status_history')
        )
        queryset = with_current_validity(queryset)
        queryset = with_open_activity(queryset)
        return with_open_lab_stay(queryset)


class IntakeCustomerView(FormView):
    form_class = IntakeCustomerForm
    template_name = 'equipment/intake_customer.html'

    def form_valid(self, form):
        customer = form.cleaned_data['customer']
        site_form = IntakeCustomerSiteForm(customer=customer)
        sites = list( site_form.fields['customer_site'].queryset[:2])

        if not sites:
            form.add_error('customer', translate('This customer has no active sites.'))
            return self.form_invalid(form)

        if len(sites) == 1:
            return redirect('equipment:intake-equipment', customer_site_id=sites[0].pk)

        return redirect('equipment:intake-site', customer_id=customer.pk)


class IntakeCustomerSiteView(FormView):
    form_class = IntakeCustomerSiteForm
    template_name = 'equipment/intake_customer_site.html'

    def dispatch(self, request, *args, **kwargs):
        self.customer = get_object_or_404(Customer, pk=kwargs['customer_id'], is_active=True)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        form = self.get_form()
        sites = list(form.fields['customer_site'].queryset[:2])

        if not sites:
            messages.warning(request, translate('This customer has no active sites.'))
            return redirect('equipment:intake-customer')

        if len(sites) == 1:
            return redirect('equipment:intake-equipment', customer_site_id=sites[0].pk)

        return self.render_to_response(self.get_context_data(form=form))

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['customer'] = self.customer
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer'] = self.customer
        return context

    def form_valid(self, form):
        customer_site = form.cleaned_data['customer_site']
        return redirect('equipment:intake-equipment', customer_site_id=customer_site.pk)

class IntakeEquipmentView(StatusFilterMixin, SearchMixin, ListView):
    model = Equipment
    template_name = 'equipment/intake_equipment.html'
    context_object_name = 'equipment_items'
    status_parameter = 'availability'
    search_fields = (
        'serial_number__icontains',
        'inventory_number__icontains',
        'model_name__icontains',
        'equipment_type__name__icontains',
        'equipment_type__short_name__icontains',
        'equipment_type__specialty__name__icontains',
    )

    def dispatch(self, request, *args, **kwargs):
        self.customer_site = get_object_or_404(
            CustomerSite.objects.select_related('customer'),
            pk=kwargs['customer_site_id'],
            is_active=True,
            customer__is_active=True,
        )
        self.queryset = get_intake_equipment(customer_site_id=self.customer_site.pk)
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.POST.get('action') == 'clear':
            request.session.pop('intake_selection', None)
            return redirect(request.get_full_path())

        form = IntakeEquipmentSelectionForm(request.POST, customer_site_id=self.customer_site.pk)
        if form.is_valid():
            selection = request.session.get('intake_selection', {})
            if selection.get('equipment_ids') and selection.get('customer_site_id') != self.customer_site.pk:
                form.add_error(None, translate('Clear the previous intake selection before selecting equipment from another site.'))
            else:
                selected_ids = set(selection.get('equipment_ids', []))
                selected_ids.update(equipment.pk for equipment in form.cleaned_data['equipment_ids'])
                request.session['intake_selection'] = {
                    'customer_site_id': self.customer_site.pk,
                    'equipment_ids': sorted(selected_ids),
                }
                return redirect(request.get_full_path())
        self.object_list = self.get_queryset()
        return self.render_to_response(self.get_context_data(selection_form=form))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer_site'] = self.customer_site
        context['customer'] = self.customer_site.customer
        selection = self.request.session.get('intake_selection', {})
        selected_ids = selection.get('equipment_ids', [])
        has_other_site_selection = bool(selected_ids and selection.get('customer_site_id') != self.customer_site.pk)

        if has_other_site_selection:
            selected_ids = []

        context['selected_ids'] = selected_ids
        context['selected_count'] = len(selected_ids)
        context['has_other_site_selection'] = has_other_site_selection

        for equipment in context['equipment_items']:
            equipment.intake_unavailability_reason = self.get_intake_unavailability_reason(equipment)
            equipment.can_be_received = not equipment.intake_unavailability_reason
            equipment.is_selected_for_intake = equipment.pk in selected_ids
            equipment.can_be_selected = equipment.can_be_received and not equipment.is_selected_for_intake and not has_other_site_selection
        context['has_selectable_equipment'] = any(equipment.can_be_selected for equipment in context['equipment_items'])

        return context

    def get_status_filters(self):
        return [
            {'value': 'available', 'label': translate('Available for intake')},
            {'value': 'in_lab', 'label': translate('In laboratory')},
            {'value': 'active', 'label': translate('All active')},
            {'value': 'archived', 'label': translate('Archived')},
        ]

    def get_status_filter(self):
        selected_filter = super().get_status_filter()
        valid_filters = {item['value'] for item in self.get_status_filters()}

        if selected_filter not in valid_filters:
            return 'available'

        return selected_filter

    def filter_by_status(self, queryset, status_filter):
        if status_filter == 'in_lab':
            return queryset.filter(is_active=True, has_open_lab_stay=True)

        if status_filter == 'active':
            return queryset.filter(is_active=True)

        if status_filter == 'archived':
            return queryset.filter(is_active=False)

        return filter_intake_eligible(queryset)

    @staticmethod
    def get_intake_unavailability_reason(equipment):
        if not equipment.is_active:
            return translate('Equipment is archived.')

        if equipment.has_open_lab_stay:
            return translate('Equipment is already in the laboratory.')

        if equipment.has_open_activity:
            return translate('Equipment has an unfinished activity.')

        if not get_allowed_inspection_types(equipment):
            return translate('The current equipment status does not allow intake.')

        return ''


class IntakeActivitiesView(TemplateView):
    template_name = 'equipment/intake_activities.html'

    def dispatch(self, request, *args, **kwargs):
        self.customer_site = get_object_or_404(
            CustomerSite.objects.select_related('customer'),
            pk=kwargs['customer_site_id'],
            is_active=True,
            customer__is_active=True,
        )
        selection = request.session.get('intake_selection', {})
        selected_ids = selection.get('equipment_ids', [])

        if not selected_ids or selection.get('customer_site_id') != self.customer_site.pk:
            messages.warning(request, translate('Select equipment before configuring activities.'))
            return redirect('equipment:intake-equipment', customer_site_id=self.customer_site.pk)

        queryset = get_intake_equipment(customer_site_id=self.customer_site.pk)
        self.equipment_items = list(filter_intake_eligible(queryset).filter(pk__in=selected_ids).order_by('pk'))

        if len(self.equipment_items) != len(selected_ids):
            messages.warning(request, translate('Some selected equipment is no longer available for intake. Please review your selection.'))
            return redirect('equipment:intake-equipment', customer_site_id=self.customer_site.pk)

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer'] = self.customer_site.customer
        context['customer_site'] = self.customer_site
        context['selected_count'] = len(self.equipment_items)
        selection = self.request.session.get('intake_selection', {})
        configuration = selection.get('configuration', {})

        if 'formset' not in context:
            formset_kwargs = {'equipment_items': self.equipment_items}
            if configuration:
                formset_kwargs['initial'] = configuration['items']

            context['formset'] = IntakeActivityFormSet(**formset_kwargs)

        if 'common_notes_form' not in context:
            context['common_notes_form'] = IntakeCommonNotesForm(
                prefix='common',
                initial={'common_notes': configuration.get('common_notes', '')},
            )

        if 'bulk_activity_form' not in context:
            context['bulk_activity_form'] = IntakeBulkActivityForm(
                equipment_items=self.equipment_items,
                prefix='bulk',
            )

        return context

    def post(self, request, *args, **kwargs):
        action = request.POST.get('action')

        if action not in ('apply_bulk', 'review'):
            return HttpResponseBadRequest('Invalid intake action.')

        selection = request.session['intake_selection']

        if 'configuration' in selection:
            selection.pop('configuration')
            request.session['intake_selection'] = selection

        if action == 'apply_bulk':
            return self.apply_bulk_activity(request)

        return self.review_intake(request)

    def apply_bulk_activity(self, request):
        formset = IntakeActivityFormSet(data=request.POST, equipment_items=self.equipment_items)
        management_form = formset.management_form
        expected_count = len(self.equipment_items)

        if (not management_form.is_valid()
                or management_form.cleaned_data['TOTAL_FORMS'] != expected_count
                or management_form.cleaned_data['INITIAL_FORMS'] != expected_count):
            return HttpResponseBadRequest('Invalid intake form count.')

        bulk_activity_form = IntakeBulkActivityForm(data=request.POST, equipment_items=self.equipment_items, prefix='bulk')
        common_notes_form = IntakeCommonNotesForm(data=request.POST, prefix='common')
        bulk_is_valid = bulk_activity_form.is_valid()
        initial = []
        applied_count = 0

        for form in formset:
            equipment = form.equipment
            equipment_id = request.POST.get(form.add_prefix('equipment_id'))

            if equipment_id != str(equipment.pk):
                return HttpResponseBadRequest('Invalid equipment selection.')

            item_data = {field_name: request.POST.get(form.add_prefix(field_name), '') for field_name in ('inspection_type', 'stay_notes', 'inspection_notes')}
            item_data['equipment_id'] = equipment.pk

            if bulk_is_valid:
                inspection_type = bulk_activity_form.cleaned_data['inspection_type']
                if inspection_type in get_allowed_inspection_types(equipment):
                    item_data['inspection_type'] = inspection_type
                    applied_count += 1

            initial.append(item_data)

        if bulk_is_valid:
            messages.success(request,
                translate('Activity applied to %(applied)s equipment items. Skipped: %(skipped)s.')
                    % {'applied': applied_count, 'skipped': expected_count - applied_count},
            )

        return self.render_to_response(
            self.get_context_data(
                formset=IntakeActivityFormSet(equipment_items=self.equipment_items, initial=initial),
                common_notes_form=common_notes_form,
                bulk_activity_form=bulk_activity_form,
            )
        )

    def review_intake(self, request):
        formset = IntakeActivityFormSet(data=request.POST, equipment_items=self.equipment_items)
        common_notes_form = IntakeCommonNotesForm(data=request.POST, prefix='common')
        formset_is_valid = formset.is_valid()
        common_notes_is_valid = common_notes_form.is_valid()

        if not (formset_is_valid and common_notes_is_valid):
            return self.render_to_response(self.get_context_data(formset=formset, common_notes_form=common_notes_form))

        items = tuple(IntakeItem(**item_data) for item_data in formset.cleaned_data)
        selection = request.session['intake_selection']
        selection['configuration'] = {
            'common_notes': common_notes_form.cleaned_data['common_notes'],
            'items': [asdict(item) for item in items],
        }
        request.session['intake_selection'] = selection

        return redirect('equipment:intake-review', customer_site_id=self.customer_site.pk)


class IntakeReviewView(TemplateView):
    template_name = 'equipment/intake_review.html'

    def get(self, request, *args, **kwargs):
        customer_site = get_object_or_404(CustomerSite.objects.select_related('customer'),
            pk=kwargs['customer_site_id'],
            is_active=True,
            customer__is_active=True,
        )
        selection = request.session.get('intake_selection', {})
        configuration = selection.get('configuration', {})
        items = configuration.get('items', [])
        selected_ids = selection.get('equipment_ids', [])

        if not items or selection.get('customer_site_id') != customer_site.pk or [item['equipment_id'] for item in items] != sorted(selected_ids):
            messages.warning(request, translate('Configure intake activities first.'))
            return redirect('equipment:intake-activities', customer_site_id=customer_site.pk)

        equipment_by_id = {equipment.pk: equipment
            for equipment in get_intake_equipment(customer_site_id=customer_site.pk).filter(pk__in=selected_ids)
        }

        if len(equipment_by_id) != len(selected_ids):
            messages.warning(request, translate('Please review your equipment selection.'))
            return redirect('equipment:intake-equipment', customer_site_id=customer_site.pk)

        activity_labels = dict(Inspection.InspectionType.choices)
        rows = [
            {'equipment': equipment_by_id[item['equipment_id']],
             'activity': activity_labels[item['inspection_type']],
             'stay_notes': item['stay_notes'],
             'inspection_notes': item['inspection_notes'],
            } for item in items
        ]

        return self.render_to_response(
            self.get_context_data(
                customer=customer_site.customer,
                customer_site=customer_site,
                rows=rows,
                selected_count=len(rows),
                common_notes=configuration['common_notes'],
            )
        )

    def post(self, request, *args, **kwargs):
        if request.POST.get('action') != 'confirm':
            return HttpResponseBadRequest('Invalid intake action.')

        customer_site = get_object_or_404(CustomerSite.objects.select_related('customer'),
            pk=kwargs['customer_site_id'],
            is_active=True,
            customer__is_active=True,
        )
        selection = request.session.get('intake_selection', {})
        configuration = selection.get('configuration', {})
        items_data = configuration.get('items', [])
        selected_ids = selection.get('equipment_ids', [])

        if not items_data or selection.get('customer_site_id') != customer_site.pk or [item['equipment_id'] for item in items_data] != sorted(selected_ids):
            messages.warning(request, translate('Configure intake activities first.'))
            return redirect('equipment:intake-activities', customer_site_id=customer_site.pk)

        items = tuple(IntakeItem(**item_data) for item_data in items_data)

        try:
            result = receive_equipment_batch(
                customer_site_id=customer_site.pk,
                items=items,
                actor=request.user,
                common_notes=configuration['common_notes'],
            )

        except ValidationError as exc:
            messages.error(request, ' '.join(exc.messages))
            return redirect('equipment:intake-review',  customer_site_id=customer_site.pk)

        result_data = asdict(result)
        result_data['received_at'] = result.received_at.isoformat()
        result_data.update({
            'total_count': result.total_count,
            'received_count': result.received_count,
            'rejected_count': result.rejected_count,
            'not_processed_count': result.not_processed_count,
            'unknown_count': result.unknown_count,
            'is_interrupted': result.is_interrupted,
        })
        request.session['intake_result'] = result_data
        request.session.pop('intake_selection', None)
        return redirect('equipment:intake-result', customer_site_id=customer_site.pk)


class IntakeEquipmentCreateView(EquipmentRegistrationMixin, CreateView):
    model = Equipment
    form_class = CustomerSiteEquipmentCreateForm
    template_name = 'equipment/intake_equipment_create.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.has_perm('equipment.add_equipment'):
            raise PermissionDenied

        self.customer_site = get_object_or_404(CustomerSite.objects.select_related('customer'),
            pk=kwargs['customer_site_id'],
            is_active=True,
            customer__is_active=True,
        )
        selection = request.session.get('intake_selection', {})
        if selection.get('equipment_ids') and selection.get('customer_site_id') != self.customer_site.pk:
            messages.warning(request, translate('Clear the previous intake selection before registering equipment for another site.'))
            return redirect('equipment:intake-equipment', customer_site_id=self.customer_site.pk)

        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['customer_site'] = self.customer_site
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer'] = self.customer_site.customer
        context['customer_site'] = self.customer_site
        return context

    def form_valid(self, form):
        form.instance.customer_site = self.customer_site
        response = super().form_valid(form)
        selection = self.request.session.get('intake_selection', {})
        selected_ids = set(selection.get('equipment_ids', []))
        selected_ids.add(self.object.pk)
        self.request.session['intake_selection'] = {'customer_site_id': self.customer_site.pk, 'equipment_ids': sorted(selected_ids)}
        messages.success(self.request, translate('Equipment registered and added to the intake selection.'))
        return response

    def get_success_url(self):
        return reverse('equipment:intake-equipment', kwargs={'customer_site_id': self.customer_site.pk})


class IntakeResultView(TemplateView):
    template_name = 'equipment/intake_result.html'

    def get(self, request, *args, **kwargs):
        customer_site = get_object_or_404(CustomerSite.objects.select_related('customer'), pk=kwargs['customer_site_id'])
        result = request.session.get('intake_result')

        if not result or result['customer_site_id'] != customer_site.pk:
            return redirect('equipment:intake-customer')

        activity_labels = dict(Inspection.InspectionType.choices)
        equipment_ids = [item['equipment_id'] for item in result['items']]
        equipment_by_id = (Equipment.objects.select_related('equipment_type').in_bulk(equipment_ids))
        rows = [
            {
                **item,
                'equipment': equipment_by_id.get(item['equipment_id']),
                'activity': activity_labels.get(item['inspection_type'], item['inspection_type']),
            } for item in result['items']
        ]

        return self.render_to_response(self.get_context_data(
                customer=customer_site.customer,
                customer_site=customer_site,
                result=result,
                received_at=parse_datetime(result['received_at']),
                rows=rows,
            )
        )