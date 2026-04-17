from django.contrib.gis.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from .managers import UserManager

class User(AbstractUser):
    class UserType(models.TextChoices):
        DONOR = 'DONOR', 'Donor'
        NGO = 'NGO', 'NGO'
        VOLUNTEER = 'VOLUNTEER', 'Volunteer'
        ADMIN = 'ADMIN', 'Admin'

    user_type = models.CharField(max_length=20, choices=UserType.choices, default=UserType.DONOR)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=15, unique=True)
    whatsapp_number = models.CharField(max_length=15, null=True, blank=True)
    quiet_hours_start = models.TimeField(null=True, blank=True)
    quiet_hours_end = models.TimeField(null=True, blank=True)
    is_profile_complete = models.BooleanField(default=False)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email', 'phone']

    objects = UserManager()

    def is_donor(self):
        return self.user_type == self.UserType.DONOR

    def is_ngo(self):
        return self.user_type == self.UserType.NGO

    def is_admin(self):
        return self.user_type == self.UserType.ADMIN

    def is_volunteer(self):
        return self.user_type == self.UserType.VOLUNTEER

    def get_notification_email(self):
        return self.email


class Organization(models.Model):
    class OrgType(models.TextChoices):
        DONOR = 'DONOR', 'Donor'
        NGO = 'NGO', 'NGO'
        BOTH = 'BOTH', 'Both'

    class VerificationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        VERIFIED = 'VERIFIED', 'Verified'
        REJECTED = 'REJECTED', 'Rejected'
        SUSPENDED = 'SUSPENDED', 'Suspended'

    user = models.OneToOneField(User, related_name='organization', on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    org_type = models.CharField(max_length=20, choices=OrgType.choices)
    location = models.PointField(geography=True, srid=4326, null=True, blank=True)
    address = models.TextField()
    city = models.CharField(max_length=100, blank=True)
    verification_status = models.CharField(max_length=20, choices=VerificationStatus.choices, default=VerificationStatus.PENDING)
    reliability_score = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal('1.00'))
    strike_count = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    cooldown_until = models.DateTimeField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    total_donations_given = models.PositiveIntegerField(default=0)
    total_pickups_completed = models.PositiveIntegerField(default=0)

    class Meta:
        indexes = [
            models.Index(fields=['verification_status', 'cooldown_until']),
        ]
        ordering = ['name']

    def can_claim_donations(self):
        return (
            self.org_type in [self.OrgType.NGO, self.OrgType.BOTH] and
            self.verification_status == self.VerificationStatus.VERIFIED and
            not self.is_on_cooldown()
        )

    def is_on_cooldown(self):
        if self.verification_status == self.VerificationStatus.SUSPENDED:
            return True
        if self.cooldown_until and timezone.now() < self.cooldown_until:
            return True
        return False

    def apply_strike(self, amount):
        self.strike_count += Decimal(str(amount))
        if self.strike_count >= Decimal('3.00'):
            self.cooldown_until = timezone.now() + timedelta(days=7)
            self.verification_status = self.VerificationStatus.SUSPENDED
        self.save()

    def get_reliability_rating(self):
        return self.reliability_score

    def reset_cooldown(self):
        self.cooldown_until = None
        self.strike_count = Decimal('0.00')
        if self.verification_status == self.VerificationStatus.SUSPENDED:
            self.verification_status = self.VerificationStatus.VERIFIED
        self.save()

    def __str__(self):
        return self.name
