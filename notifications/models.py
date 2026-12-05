from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as translate
from .choices import NotificationType, EmailStatus, SystemEmailType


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
    email_status = models.CharField(
        max_length=10,
        choices=EmailStatus.choices,
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Email status'),
    )

    email_next_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Next email attempt at'),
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


class CustomerReminder(models.Model):
    customer = models.ForeignKey(
        'customers.Customer',
        on_delete=models.PROTECT,
        related_name='reminders',
        verbose_name=translate('Customer'),
    )
    site = models.ForeignKey(
        'customers.CustomerSite',
        on_delete=models.PROTECT,
        related_name='reminders',
        null=True,
        blank=True,
        verbose_name=translate('Customer site'),
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='created_customer_reminders',
        verbose_name=translate('Created by'),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=translate('Created at'),
    )
    recipients = models.JSONField(
        verbose_name=translate('Recipients'),
    )
    subject = models.CharField(
        max_length=255,
        verbose_name=translate('Subject'),
    )
    body = models.TextField(
        verbose_name=translate('Body'),
    )
    email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Email sent at'),
    )
    email_failed_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Email failed at'),
    )
    email_status = models.CharField(
        max_length=10,
        choices=EmailStatus.choices,
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Email status'),
    )
    email_next_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Next email attempt at'),
    )

    def __str__(self):
        return f'{self.customer} - {self.subject}'

    class Meta:
        ordering = ('-created_at', '-pk')
        verbose_name = translate('Customer reminder')
        verbose_name_plural = translate('Customer reminders')


class CustomerReminderItem(models.Model):
    reminder = models.ForeignKey(
        'CustomerReminder',
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name=translate('Customer reminder'),
    )
    equipment = models.ForeignKey(
        'equipment.Equipment',
        on_delete=models.PROTECT,
        related_name='reminder_items',
        verbose_name=translate('Equipment'),
    )
    valid_until = models.DateField(
        verbose_name=translate('Valid until'),
    )

    def __str__(self):
        return f'{self.equipment} - {self.valid_until}'

    class Meta:
        ordering = ('pk',)
        verbose_name = translate('Customer reminder item')
        verbose_name_plural = translate('Customer reminder items')

        constraints = [models.UniqueConstraint(
                fields=['reminder', 'equipment'],
                name='unique_customer_reminder_equipment',
            ),
        ]


class DailyLaboratoryReport(models.Model):
    report_date = models.DateField(
        unique=True,
        verbose_name=translate('Report date'),
    )
    generated_at = models.DateTimeField(
        editable=False,
        verbose_name=translate('Generated at'),
    )
    recipient = models.EmailField(
        verbose_name=translate('Recipient'),
    )
    subject = models.CharField(
        max_length=255,
        verbose_name=translate('Subject'),
    )
    body = models.TextField(
        verbose_name=translate('Body'),
    )
    email_sent_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Email sent at'),
    )
    email_failed_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Email failed at'),
    )
    next_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Next email attempt at'),
    )

    def __str__(self):
        return f'{self.report_date} - {self.subject}'

    class Meta:
        ordering = ('-report_date',)
        verbose_name = translate('Daily laboratory report')
        verbose_name_plural = translate('Daily laboratory reports')


class SystemEmail(models.Model):
    Type = SystemEmailType
    Status = EmailStatus

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='system_emails',
        verbose_name=translate('User'),
    )
    email_type = models.CharField(
        max_length=30,
        choices=Type.choices,
        verbose_name=translate('Email type'),
    )
    recipient = models.EmailField(
        verbose_name=translate('Recipient'),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=translate('Created at'),
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name=translate('Status'),
    )
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Processed at'),
    )
    next_attempt_at = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
        verbose_name=translate('Next attempt at'),
    )

    def __str__(self):
        return f'{self.user} - {self.get_email_type_display()}'

    class Meta:
        ordering = ('created_at', 'pk')
        verbose_name = translate('System email')
        verbose_name_plural = translate('System emails')

        constraints = [models.UniqueConstraint(
            fields=['user', 'recipient', 'email_type'],
            condition=models.Q(status=EmailStatus.PENDING),
            name='unique_pending_system_email')
        ]