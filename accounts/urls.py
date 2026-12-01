from django.contrib.auth.views import LogoutView
from django.urls import path
from accounts import views

app_name = 'accounts'

urlpatterns = [
    path('register/',views.AppUserRegistrationView.as_view(),name='register'),
    path('registration-pending/',views.RegistrationPendingView.as_view(),name='registration_pending'),
    path("pending-registrations/", views.PendingRegistrationsView.as_view(), name="pending_registrations"),
    path('login/', views.AppUserLoginView.as_view(), name='login'),
    path('registration/<int:pk>/<str:action>/', views.registration_decision, name="registration_decision"),
    path('logout/', LogoutView.as_view(next_page='accounts:login'), name='logout'),
    path('profile/create/', views.ProfileUpdateView.as_view(), name='profile_update'),
    path('my-profile/', views.MyProfileUpdateView.as_view(), name='my_profile'),
    path('password-change/', views.AccountPasswordChangeView.as_view(), name='password_change'),
    path('verify-email/<str:token>/', views.verify_email, name='verify_email'),
    path('resend-verification-email/', views.resend_verification_email, name='resend_verification_email'),
]

