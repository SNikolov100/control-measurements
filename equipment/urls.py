from django.urls import path, include

from . import views

app_name = 'equipment'

urlpatterns = [
    path('', views.EquipmentListView.as_view(), name='list'),
    path('create/', views.EquipmentCreateView.as_view(), name='create'),
    path('intake/', include([
        path('', views.IntakeCustomerView.as_view(), name='intake-customer'),
        path('customer/<int:customer_id>/', views.IntakeCustomerSiteView.as_view(), name='intake-site'),
        path('site/<int:customer_site_id>/', include([
            path('', views.IntakeEquipmentView.as_view(), name='intake-equipment'),
            path('activities/', views.IntakeActivitiesView.as_view(), name='intake-activities'),
            path('review/', views.IntakeReviewView.as_view(), name='intake-review'),
            path('create-equipment/', views.IntakeEquipmentCreateView.as_view(), name='intake-equipment-create'),
            path('result/', views.IntakeResultView.as_view(), name='intake-result'),
        ])),
    ])),
    path('handover/', include([
        path('', views.HandoverCustomerView.as_view(), name='handover-customer'),
        path('customer/<int:customer_id>/', views.HandoverCustomerSiteView.as_view(), name='handover-site'),
        path('site/<int:customer_site_id>/', include([
            path('', views.HandoverEquipmentView.as_view(), name='handover-equipment'),
            path('review/', views.HandoverReviewView.as_view(), name='handover-review'),
            path('result/', views.HandoverResultView.as_view(), name='handover-result'),
        ])),
    ])),
    path('<str:equipment_slug>/', include([
        path('edit/', views.EquipmentEditView.as_view(), name='edit'),
        path('detail/', views.EquipmentDetailView.as_view(), name='detail'),
    ])),
    path('types/', include([
        path('', views.EquipmentTypeListView.as_view(), name='types-list'),
        path('create/', views.EquipmentTypeCreateView.as_view(), name='type-create'),
        path('<int:pk>/', include([
            path('edit/', views.EquipmentTypeEditView.as_view(), name='type-edit'),
            path('delete/', views.EquipmentTypeDeleteView.as_view(), name='type-delete'),
        ])),

    ])),



]