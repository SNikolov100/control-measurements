from datetime import datetime
from django.views.generic import CreateView, UpdateView, DeleteView, ListView, DetailView
from inspections.models import Inspection
from .forms import (EquipmentTypeEditForm, EquipmentTypeCreateForm, EquipmentTypeDeleteForm,CustomerSiteEquipmentCreateForm,
    IntakeActivityFormSet, EquipmentCreateForm, EquipmentEditForm, IntakeCustomerForm, HandoverEquipmentSelectionForm,
    IntakeCustomerSiteForm, IntakeEquipmentSelectionForm, IntakeCommonNotesForm, IntakeBulkActivityForm, HandoverCommonForm,
    HandoverItemFormSet)
from .models import Equipment, EquipmentType, EquipmentLabStay
from django.urls import reverse_lazy, reverse
from core.view_mixins import ConfirmedDeleteMixin, PaginationMixin, SearchMixin, StatusFilterMixin, PermissionAwareSuccessMixin
from .view_mixins import EquipmentRegistrationMixin
from django.utils.translation import gettext_lazy as translate
from .selectors import (with_current_validity, with_open_lab_stay, with_open_activity, get_intake_equipment,
    filter_intake_eligible, get_handover_lab_stays, is_ready_for_handover, with_latest_stay_completion)
from django.shortcuts import redirect, get_object_or_404
from django.views.generic import FormView
from customers.models import Customer, CustomerSite, CustomerContact
from inspections.services import get_allowed_inspection_types
from django.contrib import messages
from django.views.generic import TemplateView
from django.http import HttpResponseBadRequest
from dataclasses import asdict
from .services import IntakeItem, receive_equipment_batch, HandoverItem, handover_equipment_batch
from django.core.exceptions import PermissionDenied, ValidationError
from django.utils.dateparse import parse_datetime
import logging
from django.db import DatabaseError, InterfaceError
from core.view_mixins import ReturnToSourceMixin


logger = logging.getLogger(__name__)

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

class EquipmentTypeCreateView(ReturnToSourceMixin, CreateView):
    model = EquipmentType
    form_class = EquipmentTypeCreateForm
    template_name = 'equipment/equipment_type_create.html'
    success_url = reverse_lazy('equipment:types-list')

class EquipmentTypeEditView(ReturnToSourceMixin, UpdateView):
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
    returned_without_activity_filter = 'returned_without_activity'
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
        filters.append({'value': self.returned_without_activity_filter, 'label': translate('Returned without completed activity')})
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

        if status == self.returned_without_activity_filter:
            queryset = with_open_lab_stay(queryset)
            queryset = with_latest_stay_completion(queryset)
            return queryset.filter(has_open_lab_stay=False, latest_stay_has_completed_activity=False)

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
        queryset = with_open_lab_stay(queryset)
        return with_latest_stay_completion(queryset)

class EquipmentCreateView(ReturnToSourceMixin, EquipmentRegistrationMixin, CreateView):
    model = Equipment
    form_class = EquipmentCreateForm
    template_name = 'equipment/equipment_create.html'
    success_url = reverse_lazy('equipment:list')

class EquipmentEditView(ReturnToSourceMixin, UpdateView):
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
        queryset = with_open_lab_stay(queryset)
        return with_latest_stay_completion(queryset)


class EquipmentCustomerSelectionView(FormView):
    form_class = IntakeCustomerForm
    template_name = 'equipment/intake_customer.html'
    workflow_title = ''
    page_description = ''
    equipment_url_name = ''
    site_url_name = ''

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['workflow_title'] = self.workflow_title
        context['page_description'] = self.page_description
        return context

    def form_valid(self, form):
        customer = form.cleaned_data['customer']
        site_form = IntakeCustomerSiteForm(customer=customer)
        sites = list(site_form.fields['customer_site'].queryset[:2])

        if not sites:
            form.add_error('customer', translate('This customer has no active sites.'))
            return self.form_invalid(form)

        if len(sites) == 1:
            return redirect(self.equipment_url_name, customer_site_id=sites[0].pk)

        return redirect(self.site_url_name, customer_id=customer.pk)


class IntakeCustomerView(EquipmentCustomerSelectionView):
    workflow_title = translate('Equipment intake')
    page_description = translate('Select the customer whose equipment is being received.')
    equipment_url_name = 'equipment:intake-equipment'
    site_url_name = 'equipment:intake-site'


class HandoverCustomerView(EquipmentCustomerSelectionView):
    workflow_title = translate('Equipment handover')
    page_description = translate('Select the customer whose equipment is being handed over.')
    equipment_url_name = 'equipment:handover-equipment'
    site_url_name = 'equipment:handover-site'


class EquipmentCustomerSiteSelectionView(FormView):
    form_class = IntakeCustomerSiteForm
    template_name = 'equipment/intake_customer_site.html'
    workflow_title = ''
    customer_url_name = ''
    equipment_url_name = ''

    def dispatch(self, request, *args, **kwargs):
        self.customer = get_object_or_404(Customer, pk=kwargs['customer_id'], is_active=True)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        form = self.get_form()
        sites = list(form.fields['customer_site'].queryset[:2])

        if not sites:
            messages.warning(request, translate('This customer has no active sites.'))
            return redirect(self.customer_url_name)

        if len(sites) == 1:
            return redirect(self.equipment_url_name, customer_site_id=sites[0].pk)

        return self.render_to_response(self.get_context_data(form=form))

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['customer'] = self.customer
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer'] = self.customer
        context['workflow_title'] = self.workflow_title
        context['customer_url_name'] = self.customer_url_name
        return context

    def form_valid(self, form):
        customer_site = form.cleaned_data['customer_site']
        return redirect(self.equipment_url_name, customer_site_id=customer_site.pk)


class IntakeCustomerSiteView(EquipmentCustomerSiteSelectionView):
    workflow_title = translate('Equipment intake')
    customer_url_name = 'equipment:intake-customer'
    equipment_url_name = 'equipment:intake-equipment'


class HandoverCustomerSiteView(EquipmentCustomerSiteSelectionView):
    workflow_title = translate('Equipment handover')
    customer_url_name = 'equipment:handover-customer'
    equipment_url_name = 'equipment:handover-equipment'


class HandoverEquipmentView(StatusFilterMixin, SearchMixin, ListView):
    model = EquipmentLabStay
    template_name = 'equipment/handover_equipment.html'
    context_object_name = 'lab_stays'
    status_parameter = 'readiness'
    search_fields = (
        'equipment__serial_number__icontains',
        'equipment__inventory_number__icontains',
        'equipment__model_name__icontains',
        'equipment__equipment_type__name__icontains',
        'equipment__equipment_type__short_name__icontains',
        'equipment__equipment_type__specialty__name__icontains',
    )

    def dispatch(self, request, *args, **kwargs):
        self.customer_site = get_object_or_404(CustomerSite.objects.select_related('customer'), pk=kwargs['customer_site_id'], is_active=True, customer__is_active=True)
        self.queryset = get_handover_lab_stays(customer_site_id=self.customer_site.pk)
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        if request.POST.get('action') == 'clear':
            request.session.pop('handover_selection', None)
            return redirect(request.get_full_path())

        form = HandoverEquipmentSelectionForm(request.POST, customer_site=self.customer_site)
        if form.is_valid():
            selection = request.session.get('handover_selection', {})
            if selection.get('lab_stay_ids') and selection.get('customer_site_id') != self.customer_site.pk:
                form.add_error(None, translate('Clear the previous handover selection before selecting equipment from another site.'))
            else:
                selected_ids = set(selection.get('lab_stay_ids', []))
                selected_ids.update(stay.pk for stay in form.cleaned_data['lab_stays'])
                request.session['handover_selection'] = {'customer_site_id': self.customer_site.pk, 'lab_stay_ids': sorted(selected_ids)}
                return redirect(request.get_full_path())

        self.object_list = self.get_queryset()
        return self.render_to_response(self.get_context_data(selection_form=form))

    def get_status_filters(self):
        return [
            {'value': 'ready', 'label': translate('Ready for handover')},
            {'value': 'not_ready', 'label': translate('Not ready for handover')},
            {'value': 'all', 'label': translate('All in laboratory')},
        ]

    def get_status_filter(self):
        selected_filter = super().get_status_filter()
        valid_filters = {item['value'] for item in self.get_status_filters()}
        if selected_filter not in valid_filters:
            return 'ready'
        return selected_filter

    def filter_by_status(self, queryset, status_filter):
        lab_stays = list(queryset)
        for stay in lab_stays:
            stay.ready_for_handover = is_ready_for_handover(stay)

        if status_filter == 'ready':
            return [stay for stay in lab_stays if stay.ready_for_handover]

        if status_filter == 'not_ready':
            return [stay for stay in lab_stays if not stay.ready_for_handover]

        return lab_stays

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer_site'] = self.customer_site
        context['customer'] = self.customer_site.customer
        selection = self.request.session.get('handover_selection', {})
        selected_ids = selection.get('lab_stay_ids', [])
        has_other_site_selection = bool(selected_ids and selection.get('customer_site_id') != self.customer_site.pk)

        if has_other_site_selection:
            selected_ids = []

        context['selected_ids'] = selected_ids
        context['selected_count'] = len(selected_ids)
        context['has_other_site_selection'] = has_other_site_selection

        for stay in context['lab_stays']:
            stay.is_selected_for_handover = stay.pk in selected_ids
            stay.can_be_selected = not stay.is_selected_for_handover and not has_other_site_selection and not stay.has_active_activity

        context['has_selectable_equipment'] = any(stay.can_be_selected for stay in context['lab_stays'])
        return context


class HandoverReviewView(TemplateView):
    template_name = 'equipment/handover_review.html'

    def dispatch(self, request, *args, **kwargs):
        self.customer_site = get_object_or_404(CustomerSite.objects.select_related('customer'), pk=kwargs['customer_site_id'], is_active=True, customer__is_active=True)
        selection = request.session.get('handover_selection', {})
        selected_ids = selection.get('lab_stay_ids', [])

        if not selected_ids or selection.get('customer_site_id') != self.customer_site.pk:
            messages.warning(request, translate('Select equipment for handover first.'))
            return self.redirect_to_selection()

        self.lab_stays = list(get_handover_lab_stays(customer_site_id=self.customer_site.pk).filter(pk__in=selected_ids).order_by('pk'))

        if len(self.lab_stays) != len(selected_ids):
            messages.warning(request, translate('Some selected equipment is no longer available. Clear the selection and select equipment again.'))
            return self.redirect_to_selection()

        if any(stay.has_active_activity for stay in self.lab_stays):
            messages.warning(request, translate('An activity is in progress on selected equipment. Interrupt or complete the activity, or clear the selection and select equipment again.'))
            return self.redirect_to_selection()

        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        common_form = HandoverCommonForm(request.POST, customer_site=self.customer_site)
        formset = HandoverItemFormSet(request.POST, lab_stays=self.lab_stays)
        common_form_valid = common_form.is_valid()
        formset_valid = formset.is_valid()

        if not common_form_valid or not formset_valid:
            return self.render_to_response(self.get_context_data(common_form=common_form, formset=formset))

        items = tuple(
            HandoverItem(
                equipment_id=form.lab_stay.equipment_id,
                lab_stay_id=form.lab_stay.pk,
                handover_reason=form.cleaned_data['handover_reason'],
            )
            for form in formset
        )

        contact = common_form.cleaned_data['handover_contact']

        try:
            handed_over_stays = handover_equipment_batch(
                customer_site_id=self.customer_site.pk,
                items=items,
                actor=request.user,
                handover_contact_id=contact.pk,
                handover_notes=common_form.cleaned_data['handover_notes'],
            )

        except ValidationError as exc:
            common_form.add_error(None, exc)
            return self.render_to_response(self.get_context_data(common_form=common_form, formset=formset))


        except DatabaseError as exc:
            logger.error('Database error during handover. Customer site ID: %s. Error type: %s.', self.customer_site.pk, type(exc).__name__)
            messages.error(request, translate('The handover result could not be confirmed. Check the equipment status before trying again.'))
            return self.redirect_to_selection()

        request.session['handover_result'] = {
            'customer_site_id': self.customer_site.pk,
            'handed_over_at': (handed_over_stays[0].handed_over_at.isoformat()),
            'handover_contact_name': (handed_over_stays[0].handover_contact.full_name),
            'handover_notes': handed_over_stays[0].handover_notes,
            'handed_over_items': [{'equipment_id': stay.equipment_id, 'lab_stay_id': stay.pk, 'handover_reason': stay.handover_reason} for stay in handed_over_stays
            ],
        }
        request.session.pop('handover_selection', None)

        return redirect('equipment:handover-result', customer_site_id=self.customer_site.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['customer_site'] = self.customer_site
        context['customer'] = self.customer_site.customer
        context['selected_count'] = len(self.lab_stays)

        if 'common_form' not in context:
            context['common_form'] = HandoverCommonForm(customer_site=self.customer_site)

        if 'formset' not in context:
            context['formset'] = HandoverItemFormSet(lab_stays=self.lab_stays)

        return context

    def redirect_to_selection(self):
        return redirect('equipment:handover-equipment', customer_site_id=self.customer_site.pk)


class HandoverResultView(TemplateView):
    template_name = 'equipment/handover_result.html'

    def dispatch(self, request, *args, **kwargs):
        self.customer_site = get_object_or_404(CustomerSite.objects.select_related('customer'), pk=kwargs['customer_site_id'])
        self.result = request.session.get('handover_result', {})

        if self.result.get('customer_site_id') != self.customer_site.pk or not self.result.get('handed_over_items'):
            messages.warning(request, translate('No handover result is available.'))
            return redirect('equipment:handover-equipment', customer_site_id=self.customer_site.pk)

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        handed_over_items = self.result['handed_over_items']
        equipment_ids = [item['equipment_id'] for item in handed_over_items]
        equipment_by_id = (Equipment.objects.select_related('equipment_type').in_bulk(equipment_ids))
        result_items = [{**item, 'equipment': equipment_by_id.get(item['equipment_id'])} for item in handed_over_items]

        context['customer_site'] = self.customer_site
        context['customer'] = self.customer_site.customer
        context['handed_over_at'] = datetime.fromisoformat(self.result['handed_over_at'])
        context['handover_contact_name'] = (self.result['handover_contact_name'])
        context['handover_notes'] = self.result.get('handover_notes', '')
        context['handed_over_count'] = len(handed_over_items)
        context['result_items'] = result_items
        return context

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
                customer_site=self.customer_site,
                prefix='common',
                initial={
                    'common_notes': configuration.get('common_notes', ''),
                    'intake_contact': configuration.get('intake_contact_id'),
                },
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
        common_notes_form = IntakeCommonNotesForm(data=request.POST, customer_site=self.customer_site, prefix='common')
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
        common_notes_form = IntakeCommonNotesForm(data=request.POST, customer_site=self.customer_site, prefix='common')
        formset_is_valid = formset.is_valid()
        common_notes_is_valid = common_notes_form.is_valid()

        if not (formset_is_valid and common_notes_is_valid):
            return self.render_to_response(self.get_context_data(formset=formset, common_notes_form=common_notes_form))

        items = tuple(IntakeItem(**item_data) for item_data in formset.cleaned_data)
        selection = request.session['intake_selection']
        intake_contact = common_notes_form.cleaned_data['intake_contact']
        selection['configuration'] = {
            'common_notes': common_notes_form.cleaned_data['common_notes'],
            'intake_contact_id': intake_contact.pk if intake_contact else None,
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

        intake_contact = None
        intake_contact_id = configuration.get('intake_contact_id')

        if intake_contact_id is not None:
            intake_contact = CustomerContact.objects.filter(pk=intake_contact_id, site=customer_site, is_active=True).first()
            if intake_contact is None:
                messages.warning(request, translate('Please select a valid responsible contact.'))
                return redirect('equipment:intake-activities', customer_site_id=customer_site.pk)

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
                intake_contact=intake_contact,
                common_notes=configuration['common_notes'],
            )
        )

    def post(self, request, *args, **kwargs):
        if request.POST.get('action') != 'confirm':
            return HttpResponseBadRequest('Invalid intake action.')

        customer_site = get_object_or_404(
            CustomerSite.objects.select_related('customer'),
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
            inspections = receive_equipment_batch(
                customer_site_id=customer_site.pk,
                items=items,
                actor=request.user,
                common_notes=configuration['common_notes'],
                intake_contact_id=configuration.get('intake_contact_id'),
            )

        except ValidationError as exc:
            messages.error(request, ' '.join(exc.messages))
            return redirect('equipment:intake-review', customer_site_id=customer_site.pk)

        except (DatabaseError, InterfaceError) as exc:
            logger.error('Database error during intake. Customer site ID: %s. Error type: %s.', customer_site.pk, type(exc).__name__)
            messages.error(request, translate('The intake result could not be confirmed. Verify the equipment status before retrying.'))
            return redirect('equipment:intake-equipment', customer_site_id=customer_site.pk)

        intake_contact = inspections[0].lab_stay.intake_contact
        request.session['intake_result'] = {
            'intake_contact_name': intake_contact.full_name if intake_contact else '',
            'customer_site_id': customer_site.pk,
            'received_at': inspections[0].lab_stay.received_at.isoformat(),
            'received_items': [
                {
                    'equipment_id': inspection.lab_stay.equipment_id,
                    'inspection_type': inspection.inspection_type,
                    'lab_stay_id': inspection.lab_stay_id,
                    'inspection_id': inspection.pk,
                }
                for inspection in inspections
            ],
        }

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

        if not result or result['customer_site_id'] != customer_site.pk or not result.get('received_items'):
            return redirect('equipment:intake-customer')

        items = result['received_items']
        activity_labels = dict(Inspection.InspectionType.choices)
        equipment_ids = [item['equipment_id'] for item in items]
        equipment_by_id = Equipment.objects.select_related('equipment_type').in_bulk(equipment_ids)
        rows = [
            {
                **item,
                'equipment': equipment_by_id.get(item['equipment_id']),
                'activity': activity_labels.get(item['inspection_type'], item['inspection_type']),
            } for item in items
        ]

        return self.render_to_response(
            self.get_context_data(
                customer=customer_site.customer,
                customer_site=customer_site,
                intake_contact_name=result.get('intake_contact_name', ''),
                received_at=parse_datetime(result['received_at']),
                rows=rows,
            )
        )