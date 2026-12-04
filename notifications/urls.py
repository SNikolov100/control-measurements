from django.urls import path, include
from . import views
app_name = 'notifications'

urlpatterns = [
    path('reminders/', include([
        path('', views.CustomerReminderListView.as_view(), name='reminder-history'),
        path(
    '<int:pk>/', views.CustomerReminderDetailView.as_view(), name='reminder-detail'),
    ])),
    path('customers/<int:customer_id>/', include([
        path('reminder/', views.CustomerReminderView.as_view(), name='customer-reminder'),
        path('sites/<int:site_id>/reminder/', views.CustomerReminderView.as_view(), name='site-reminder'),
    ])),

]