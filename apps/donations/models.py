from django.contrib.gis.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.accounts.models import Organization, User
from datetime import timedelta
from django.db.models import Q

class Donation(models.Model):
    class StatusChoices(models.TextChoices):
        AVAILABLE = 'AVAILABLE', 'Available'
        CLAIMED = 'CLAIMED', 'Claimed'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        PICKED_UP = 'PICKED_UP', 'Picked Up'
        DELIVERED = 'DELIVERED', 'Delivered'
        EXPIRED = 'EXPIRED', 'Expired'
        CANCELLED = 'CANCELLED', 'Cancelled'
        NO_SHOW = 'NO_SHOW', 'No Show'

    donor = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='donations_given')
    food_type = models.CharField(max_length=100)
    quantity_servings = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(10000)])
    description = models.TextField(blank=True)
    special_instructions = models.TextField(blank=True)
    location = models.PointField(geography=True, srid=4326)
    address = models.TextField()
    pickup_window_start = models.DateTimeField()
    pickup_window_end = models.DateTimeField()
    expires_at = models.DateTimeField()
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.AVAILABLE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['status', 'expires_at']),
            models.Index(fields=['status', 'pickup_window_end']),
        ]
        ordering = ['-created_at']

    def clean(self):
        super().clean()
        if not self.pk:
            if self.pickup_window_start and self.pickup_window_start < timezone.now() + timedelta(minutes=30):
                raise ValidationError("pickup_window_start must be at least 30 minutes in the future.")
            if self.pickup_window_end and self.pickup_window_start and self.pickup_window_end < self.pickup_window_start + timedelta(hours=2):
                raise ValidationError("pickup_window_end must be at least 2 hours after start.")

    def save(self, *args, **kwargs):
        self.full_clean()
        if not self.expires_at:
            self.expires_at = self.pickup_window_end
        super().save(*args, **kwargs)

    def is_available(self):
        return self.status == self.StatusChoices.AVAILABLE

    def is_expired(self):
        return self.status == self.StatusChoices.EXPIRED

    def time_until_expiry(self):
        if self.expires_at > timezone.now():
            return self.expires_at - timezone.now()
        return timedelta(0)

    def get_active_claim(self):
        return self.claims.filter(status__in=[Claim.StatusChoices.HOLD, Claim.StatusChoices.CONFIRMED]).first()


class Claim(models.Model):
    class StatusChoices(models.TextChoices):
        HOLD = 'HOLD', 'Hold'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        CANCELLED = 'CANCELLED', 'Cancelled'
        EXPIRED = 'EXPIRED', 'Expired'
        NO_SHOW = 'NO_SHOW', 'No Show'

    donation = models.ForeignKey(Donation, on_delete=models.CASCADE, related_name='claims')
    ngo = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name='claims_made')
    status = models.CharField(max_length=20, choices=StatusChoices.choices, default=StatusChoices.HOLD)
    hold_expires_at = models.DateTimeField()
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancellation_reason = models.TextField(blank=True)
    reminder_sent = models.BooleanField(default=False)
    pickup_reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['donation'],
                condition=Q(status__in=['HOLD', 'CONFIRMED']),
                name='unique_active_claim'
            )
        ]
        indexes = [
            models.Index(fields=['status', 'hold_expires_at']),
        ]

    def save(self, *args, **kwargs):
        if not self.hold_expires_at:
            self.hold_expires_at = timezone.now() + timedelta(minutes=30)
        super().save(*args, **kwargs)

    def is_hold_expired(self):
        return self.status == self.StatusChoices.HOLD and getattr(self, 'hold_expires_at', timezone.now()) < timezone.now()

    def time_until_hold_expiry(self):
        if self.hold_expires_at and self.hold_expires_at > timezone.now():
            return self.hold_expires_at - timezone.now()
        return timedelta(0)

    def confirm(self):
        self.status = self.StatusChoices.CONFIRMED
        self.confirmed_at = timezone.now()
        self.save()
        self.donation.status = Donation.StatusChoices.CONFIRMED
        self.donation.save()

    def cancel(self, reason=''):
        self.status = self.StatusChoices.CANCELLED
        self.cancelled_at = timezone.now()
        self.cancellation_reason = reason
        self.save()
        self.donation.status = Donation.StatusChoices.AVAILABLE
        self.donation.save()


class DonationPhoto(models.Model):
    class PhotoTypeChoices(models.TextChoices):
        PRE_PICKUP = 'PRE_PICKUP', 'Pre Pickup'
        POST_PICKUP = 'POST_PICKUP', 'Post Pickup'
        DELIVERY = 'DELIVERY', 'Delivery'

    donation = models.ForeignKey(Donation, on_delete=models.CASCADE, related_name='photos')
    photo = models.ImageField(upload_to='photos/%Y/%m/%d')
    photo_hash = models.CharField(max_length=64)
    photo_type = models.CharField(max_length=20, choices=PhotoTypeChoices.choices, default=PhotoTypeChoices.POST_PICKUP)
    file_size_bytes = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)
    is_flagged = models.BooleanField(default=False)
    flag_reason = models.TextField(blank=True)


class DonationEvent(models.Model):
    class EventTypeChoices(models.TextChoices):
        CREATED = 'CREATED', 'Created'
        CLAIMED = 'CLAIMED', 'Claimed'
        HOLD_EXPIRED = 'HOLD_EXPIRED', 'Hold Expired'
        CONFIRMED = 'CONFIRMED', 'Confirmed'
        OTP_SENT = 'OTP_SENT', 'OTP Sent'
        OTP_VERIFIED = 'OTP_VERIFIED', 'OTP Verified'
        OTP_FAILED = 'OTP_FAILED', 'OTP Failed'
        PICKED_UP = 'PICKED_UP', 'Picked Up'
        DELIVERED = 'DELIVERED', 'Delivered'
        NO_SHOW = 'NO_SHOW', 'No Show'
        CANCELLED = 'CANCELLED', 'Cancelled'
        EXPIRED = 'EXPIRED', 'Expired'
        STRIKE_APPLIED = 'STRIKE_APPLIED', 'Strike Applied'
        COOLDOWN_SET = 'COOLDOWN_SET', 'Cooldown Set'

    donation = models.ForeignKey(Donation, on_delete=models.CASCADE, related_name='events')
    event_type = models.CharField(max_length=30, choices=EventTypeChoices.choices)
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    metadata = models.JSONField(default=dict)

    class Meta:
        ordering = ['timestamp']

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise PermissionError("DonationEvent records are immutable and cannot be updated")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("DonationEvent records cannot be deleted")

    @classmethod
    def log(cls, donation, event_type, actor=None, **metadata_kwargs):
        event = cls(
            donation=donation,
            event_type=event_type,
            actor=actor,
            metadata=metadata_kwargs
        )
        # Call the parent's save to bypass the overridden save constraint, though since pk is None it will pass.
        # But directly saving is safe because pk is None initially.
        super(DonationEvent, event).save()
        return event
