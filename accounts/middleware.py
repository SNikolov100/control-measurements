from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.utils.deprecation import MiddlewareMixin
from .access import get_access_state
from .permissions import PUBLIC_VIEWS, can_access_view
from rest_framework.views import APIView
from django.conf import settings
from django.views.static import serve
from .models import Person


class AccessControlMiddleware(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        api_view_class = getattr(view_func, 'cls', None)
        if isinstance(api_view_class, type) and issubclass(api_view_class, APIView):
            return None

        view_name = request.resolver_match.view_name
        request.access_state = get_access_state(request.user)
        if view_name in PUBLIC_VIEWS:
            return None

        if request.access_state == 'anonymous':
            return redirect_to_login(request.get_full_path())

        if settings.DEBUG and view_func is serve:
            photo_name = view_kwargs.get('path', '')

            if photo_name.startswith('persons/'):
                if request.access_state != 'ready' or not request.user.is_active or request.method not in ('GET', 'HEAD'):
                    raise PermissionDenied

                if request.user.is_superuser:
                    return None

                if Person.objects.filter(pk=request.user.person_id, photo=photo_name).exists():
                    return None

                if request.user.has_perm('employees.view_employee') and Person.objects.filter(photo=photo_name, employee__isnull=False).exists():
                    return None

                raise PermissionDenied

        if can_access_view(request.user, view_name, request.method, access_state=request.access_state):
            return None

        if request.access_state != 'ready':
            return redirect('core:home')

        raise PermissionDenied
