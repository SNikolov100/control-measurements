from django.urls import path, include
from accounts.api_views import ReadyTokenObtainPairView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from equipment.api_views import EquipmentTypeListCreateAPIView, EquipmentTypeDetailAPIView
from inspections.api_views import InspectionViewSet
from rest_framework.routers import SimpleRouter
from rest_framework_simplejwt.views import TokenRefreshView, TokenBlacklistView


router = SimpleRouter(use_regex_path=False)
router.register('inspections', InspectionViewSet, basename='api-inspection')

urlpatterns = [
    path('token/', include([
        path('', ReadyTokenObtainPairView.as_view(), name='token_obtain_pair'),
        path('refresh/', TokenRefreshView.as_view(), name='token_refresh'),
        path('blacklist/', TokenBlacklistView.as_view(), name='token_blacklist'),
    ])),
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('equipment-types/', EquipmentTypeListCreateAPIView.as_view(), name='api-equipment-type-list'),
    path('equipment-types/<int:pk>/', EquipmentTypeDetailAPIView.as_view(), name='api-equipment-type-detail'),
] + router.urls