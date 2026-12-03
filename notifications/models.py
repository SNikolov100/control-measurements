from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as translate
from .choices import NotificationType


class Notification(models.Model):
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=translate('Recipient'),
    )
    inspection = models.ForeignKey(
        'inspections.Inspection',
        on_delete=models.CASCADE,
        related_name='notifications',
        verbose_name=translate('Inspection'),
    )
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        verbose_name=translate('Notification type'),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=translate('Created at'),
    )
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name=translate('Read at'),
    )
    email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Email sent at'),
    )
    email_needs_dispatch = models.BooleanField(
        default=False,
        verbose_name=translate('Email needs dispatch'),
    )

    @property
    def is_read(self):
        return self.read_at is not None

    def __str__(self):
        return f'{self.recipient} - {self.get_notification_type_display()}'

    class Meta:
        ordering = ('-created_at', '-pk')
        verbose_name = translate('Notification')
        verbose_name_plural = translate('Notifications')
        indexes = [models.Index(fields=['recipient', 'read_at'], name='notif_recipient_read_idx')]
