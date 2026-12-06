from django.db.models import ProtectedError, Q
from django.utils.translation import gettext_lazy as translate
from .base_forms import DeleteConfirmationForm
import re
from django.db import connections
from accounts.permissions import can_access_view
from django.urls import resolve, reverse
from urllib.parse import urlsplit
from django.urls import Resolver404
from django.utils.http import url_has_allowed_host_and_scheme


class SingleRecordFormViewMixin:
    model = None

    def get_record(self):
        return self.model.objects.first()

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = self.get_record()
        return kwargs

    def get_form(self, form_class=None):
        from accounts.permissions import can_access_view
        form = super().get_form(form_class)
        self.can_edit_settings = can_access_view(
            self.request.user, self.request.resolver_match.view_name, 'POST')
        if not self.can_edit_settings:
            for field in form.fields.values():
                field.disabled = True
        return form

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['can_edit_settings'] = self.can_edit_settings
        return context

    def form_valid(self, form):
        self.object = form.save()
        return super().form_valid(form)

class ConfirmedDeleteMixin:
    http_method_names = ['get', 'post', 'head', 'options']
    form_class = DeleteConfirmationForm
    deletion_error_message = translate('This record cannot be deleted because it is currently in use.')

    def is_deletion_blocked(self):
        return False

    def get_deletion_error_message(self):
        return self.deletion_error_message

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.is_deletion_blocked():
            context['deletion_blocked'] = True
            context['deletion_error'] = self.get_deletion_error_message()

        return context

    def render_deletion_blocked(self, form):
        context = self.get_context_data(form=form)
        context['deletion_blocked'] = True
        context['deletion_error'] = self.get_deletion_error_message()
        return self.render_to_response(context)

    def form_valid(self, form):
        if self.is_deletion_blocked():
            return self.render_deletion_blocked(form)

        try:
            return super().form_valid(form)
        except ProtectedError:
            return self.render_deletion_blocked(form)

class PaginationMixin:
    default_page_size = 10
    page_size_choices = (5, 10, 15, 20, 25, 100)
    page_size_parameter = 'page_size'

    def get_paginate_by(self, queryset):
        requested_page_size = self.request.GET.get(self.page_size_parameter)

        try:
            page_size = int(requested_page_size)
        except (TypeError, ValueError):
            return self.default_page_size

        if page_size not in self.page_size_choices:
            return self.default_page_size

        return page_size

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        current_page_size = self.get_paginate_by(self.object_list)
        context['page_size_choices'] = self.page_size_choices
        context['current_page_size'] = current_page_size
        query_parameters = self.request.GET.copy()
        query_parameters.pop('page', None)
        context['pagination_query'] = query_parameters.urlencode()
        preserved_parameters = []

        for parameter_name, values in self.request.GET.lists():
            if parameter_name in {'page',self.page_size_parameter}:
                continue

            for value in values:
                preserved_parameters.append(
                    (parameter_name,value,)
                )

        context['pagination_preserved_parameters'] = preserved_parameters
        page_obj = context.get('page_obj')
        paginator = context.get('paginator')

        if page_obj is not None and paginator is not None:
            context['pagination_page_range'] = (paginator.get_elided_page_range(
                    page_obj.number,
                    on_each_side=1,
                    on_ends=1,
                )
            )

            context['pagination_ellipsis'] = paginator.ELLIPSIS

        return context

class SearchMixin:
    search_parameter = 'search'
    search_fields = ()
    search_distinct = False

    def get_search_query(self):
        return self.request.GET.get(self.search_parameter,'',).strip()

    def get_search_fields(self):
        return self.search_fields

    def get_queryset(self):
        queryset = super().get_queryset()
        search_query = self.get_search_query()
        if not search_query:
            return queryset

        is_sqlite = connections[queryset.db].vendor == 'sqlite'
        escaped_query = re.escape(search_query)
        search_condition = Q()

        for field_name in self.get_search_fields():
            lookup = field_name
            value = search_query

            if is_sqlite and field_name.endswith('__icontains'):
                field_path = field_name.removesuffix('__icontains')
                lookup = f'{field_path}__iregex'
                value = escaped_query

            search_condition |= Q(**{lookup: value})

        queryset = queryset.filter(search_condition)
        if self.search_distinct:
            queryset = queryset.distinct()

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.get_search_query()
        context['search_parameter'] = (self.search_parameter)
        preserved_parameters = []

        for parameter_name, values in self.request.GET.lists():
            if parameter_name in {'page',self.search_parameter,}:
                continue

            for value in values:
                preserved_parameters.append((parameter_name,value,))

        context['search_preserved_parameters'] = preserved_parameters
        clear_parameters = self.request.GET.copy()
        clear_parameters.pop('page', None)
        clear_parameters.pop(self.search_parameter, None)
        context['search_clear_query'] = clear_parameters.urlencode()

        return context


class StatusFilterMixin:
    status_parameter = 'status'
    status_field = 'status'
    status_choices = None
    default_status_filter = ''

    def get_status_filter(self):
        return self.request.GET.get(self.status_parameter, self.default_status_filter).strip()

    def get_status_choices(self):
        if self.status_choices is None:
            raise NotImplementedError('Define status_choices on the view.')

        return self.status_choices

    def get_status_filters(self):
        filters = [{'value': '', 'label': translate('All')}]
        filters.extend({'value': status.value, 'label': status.label} for status in self.get_status_choices())
        return filters

    def filter_by_status(self, queryset, status_filter):
        valid_statuses = {status.value for status in self.get_status_choices()}

        if status_filter not in valid_statuses:
            return queryset
        return queryset.filter(**{self.status_field: status_filter})

    def get_queryset(self):
        queryset = super().get_queryset()
        return self.filter_by_status(queryset, self.get_status_filter(),)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        current_status_filter = self.get_status_filter()
        status_filters = self.get_status_filters()
        current_status_label = ''

        for status_filter in status_filters:
            if status_filter['value'] == current_status_filter:
                current_status_label = status_filter['label']
                break

        context['status_filters'] = status_filters
        context['current_status_filter'] = current_status_filter
        context['current_status_label'] = current_status_label
        query_parameters = self.request.GET.copy()
        query_parameters.pop('page', None)
        query_parameters.pop(self.status_parameter, None)
        context['status_filter_query'] = query_parameters.urlencode()
        return context

class PermissionAwareSuccessMixin:
    def get_preferred_success_url(self):
        return super().get_success_url()

    def get_success_url(self):
        url = self.get_preferred_success_url()
        target = resolve(urlsplit(str(url)).path)
        if can_access_view(self.request.user, target.view_name):
            return url
        return reverse('core:home')


class ReturnToSourceMixin(PermissionAwareSuccessMixin):
    allowed_return_views = {'equipment:list', 'equipment:detail', 'equipment:types-list', 'customers:site-details', 'core:home'}

    def get_return_url(self):
        if self.request.method == 'POST':
            url = self.request.POST.get('next', '')
        else:
            url = self.request.GET.get('next', '')

        if not url.startswith('/'):
            return None

        if not url_has_allowed_host_and_scheme(url, allowed_hosts=set()):
            return None

        try:
            target = resolve(urlsplit(url).path)
        except (Resolver404, ValueError):
            return None

        if target.view_name not in self.allowed_return_views:
            return None

        if not can_access_view(self.request.user, target.view_name):
            return None

        return url

    def get_success_url(self):
        return self.get_return_url() or super().get_success_url()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['next_url'] = self.get_return_url()
        return context