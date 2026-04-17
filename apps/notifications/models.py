from django.db import models
from apps.accounts.models import User

class NotificationLog(models.Model):
    class ChannelChoices(models.TextChoices):
        EMAIL = 'EMAIL', 'Email'
        CONSOLE = 'CONSOLE', 'Console'

    class StatusChoices(models.TextChoices):
        QUEUED = 'QUEUED', 'Queued'
        SENT = 'SENT', 'Sent'
        FAILED = 'FAILED', 'Failed'

    recipient = models.ForeignKey(User, on_delete=models.CASCADE)
    channel = models.CharField(max_length=20, choices=ChannelChoices.choices)
    subject = models.CharField(max_length=200)
    message_body = models.TextField()
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.QUEUED)
    sent_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    retry_count = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
