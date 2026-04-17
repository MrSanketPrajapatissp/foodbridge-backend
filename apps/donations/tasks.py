from celery import shared_task
from django.db import transaction
from django.utils import timezone
from .models import Donation, Claim, DonationEvent
from decimal import Decimal

@shared_task(bind=True, max_retries=3)
def expire_claim_holds(self):
    try:
        now = timezone.now()
        claims = Claim.objects.filter(status=Claim.StatusChoices.HOLD, hold_expires_at__lt=now)
        for claim in claims:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim.id)
                if claim.status == Claim.StatusChoices.HOLD:
                    claim.status = Claim.StatusChoices.EXPIRED
                    claim.save()
                    
                    donation = claim.donation
                    donation.status = Donation.StatusChoices.AVAILABLE
                    donation.save()
                    
                    claim.ngo.apply_strike(Decimal('0.25'))
                    
                    DonationEvent.log(donation, DonationEvent.EventTypeChoices.HOLD_EXPIRED)
                    DonationEvent.log(donation, DonationEvent.EventTypeChoices.STRIKE_APPLIED, metadata={'amount': 0.25, 'ngo_id': claim.ngo.id})
                    
                    from apps.notifications.tasks import notify_matched_ngos
                    notify_matched_ngos.delay(donation.id)
    except Exception as exc:
        self.retry(exc=exc, countdown=30)


@shared_task(bind=True, max_retries=3)
def detect_no_shows(self):
    try:
        now = timezone.now()
        from datetime import timedelta
        # pick up window ended 15 mins ago
        threshold = now - timedelta(minutes=15)
        
        claims = Claim.objects.filter(
            status=Claim.StatusChoices.CONFIRMED, 
            donation__pickup_window_end__lt=threshold,
            verification__otp_verified_at__isnull=True
        ).select_related('donation', 'ngo', 'verification')

        for claim in claims:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim.id)
                if claim.status == Claim.StatusChoices.CONFIRMED:
                    claim.status = Claim.StatusChoices.NO_SHOW
                    claim.save()
                    
                    donation = claim.donation
                    donation.status = Donation.StatusChoices.NO_SHOW
                    donation.save()
                    
                    claim.ngo.apply_strike(Decimal('1.0'))
                    
                    DonationEvent.log(donation, DonationEvent.EventTypeChoices.NO_SHOW)
                    DonationEvent.log(donation, DonationEvent.EventTypeChoices.STRIKE_APPLIED, metadata={'amount': 1.0, 'ngo_id': claim.ngo.id})
                    
                    from apps.notifications.service import EmailNotificationService
                    EmailNotificationService().send_no_show_notification(donation.donor.user, donation)

    except Exception as exc:
        self.retry(exc=exc, countdown=30)

@shared_task(bind=True, max_retries=3)
def expire_donations(self):
    try:
        now = timezone.now()
        donations = Donation.objects.filter(
            status__in=[Donation.StatusChoices.AVAILABLE, Donation.StatusChoices.CLAIMED],
            expires_at__lt=now
        )
        for donation in donations:
            with transaction.atomic():
                donation = Donation.objects.select_for_update().get(id=donation.id)
                if donation.status in [Donation.StatusChoices.AVAILABLE, Donation.StatusChoices.CLAIMED]:
                    donation.status = Donation.StatusChoices.EXPIRED
                    donation.save()
                    
                    DonationEvent.log(donation, DonationEvent.EventTypeChoices.EXPIRED)
    except Exception as exc:
        self.retry(exc=exc, countdown=30)
