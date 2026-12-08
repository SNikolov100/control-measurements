from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse
from .tokens import make_email_verification_token


def send_registration_rejected_email(user):
    return send_mail(
        subject='Registration request — Control Measurements',
        message=(
            'Hello,\n\n'
            'Your registration request for Control Measurements '
            'has been rejected.\n\n'
            'If you believe this is a mistake, '
            'please contact the administrator.\n'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )


def send_queued_verification_email(user) -> int:
    token = make_email_verification_token(user)
    path = reverse('accounts:verify_email', kwargs={'token': token})
    verification_url = f'{settings.PUBLIC_BASE_URL}{path}'

    return send_mail(
        subject='Confirm your email — Control Measurements',
        message=(
            'Your registration has been approved.\n\n'
            'Please open the link below to confirm your email address:\n\n'
            f'{verification_url}\n\n'
            'This link is valid for 24 hours.'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def send_registration_requested_email(user, recipient: str) -> int:
    path = reverse('accounts:pending_registrations')
    review_url = f'{settings.PUBLIC_BASE_URL}{path}'

    return send_mail(
        subject='New registration request — Control Measurements',
        message=(
            'Hello,\n\n'
            'A new user has registered and is awaiting approval.\n\n'
            f'Email: {user.email}\n\n'
            'Please review the registration request:\n'
            f'{review_url}\n\n'
            'Best regards,\n'
            'Control Measurements'
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient],
        fail_silently=False,
    )