from django.db import models
from apps.donations.models import Claim, DonationPhoto
from apps.accounts.models import User
from django.utils import timezone
from utils.otp import generate_secure_otp, verify_secure_otp

class PickupVerification(models.Model):
    claim = models.OneToOneField(Claim, on_delete=models.CASCADE, related_name='verification')
    otp_hash = models.CharField(max_length=128, blank=True)
    otp_expires_at = models.DateTimeField(null=True, blank=True)
    otp_attempt_count = models.PositiveSmallIntegerField(default=0)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    otp_verified_at = models.DateTimeField(null=True, blank=True)
    pickup_photo = models.ForeignKey(DonationPhoto, null=True, blank=True, on_delete=models.SET_NULL)
    verified_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL)

    def generate_otp(self):
        otp, otp_hash = generate_secure_otp()
        self.otp_hash = otp_hash
        self.otp_expires_at = self.claim.donation.pickup_window_end
        self.otp_attempt_count = 0
        self.save()
        return otp

    def verify_otp(self, attempt):
        if self.is_locked() or self.is_expired():
            return False

        self.otp_attempt_count += 1
        
        if verify_secure_otp(attempt, self.otp_hash):
            self.otp_verified_at = timezone.now()
            self.save()
            return True
        
        self.save()
        return False

    def is_expired(self):
        if not self.otp_expires_at:
            return True
        return self.otp_expires_at < timezone.now()

    def has_attempts_remaining(self):
        return self.otp_attempt_count < self.max_attempts

    def is_locked(self):
        return not self.has_attempts_remaining()
