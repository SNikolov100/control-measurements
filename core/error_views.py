from django.views.csrf import csrf_failure


def csrf_failure_view(request, reason=''):
    return csrf_failure(request, reason=reason, template_name='errors/403_csrf.html')