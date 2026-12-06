from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.template.loader import render_to_string
from django.urls import resolve, Resolver404
from rest_framework.views import APIView


class MaintenanceModeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not settings.MAINTENANCE_MODE:
            return self.get_response(request)

        if self._is_api_request(request):
            response = JsonResponse({'detail': 'The system is temporarily unavailable due to maintenance.'}, status=503)
        else:
            response = HttpResponse(render_to_string('errors/503.html'), status=503)

        response['Cache-Control'] = 'no-store'
        return response

    @staticmethod
    def _is_api_request(request):
        try:
            match = resolve(request.path_info)
        except Resolver404:
            return False

        api_view_class = getattr(match.func, 'cls', None)
        return isinstance(api_view_class, type) and issubclass(api_view_class, APIView)