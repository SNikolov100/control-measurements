"""
URL configuration for Control_measurements project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from functools import partial
from django.views import defaults

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('equipment/', include('equipment.urls')),
    path('customers/', include('customers.urls')),
    path('employees/', include('employees.urls')),
    path('inspections/', include('inspections.urls')),
    path('accounts/', include('accounts.urls')),
    path('', include('public.urls')),
    path('api/', include('Control_measurements.api_urls')),
    path('notifications/', include('notifications.urls')),
]

handler403 = partial(defaults.permission_denied, template_name='errors/403.html')
handler404 = partial(defaults.page_not_found, template_name='errors/404.html')
handler500 = partial(defaults.server_error, template_name='errors/500.html')


if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
