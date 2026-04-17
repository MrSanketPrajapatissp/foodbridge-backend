from celery import shared_task
from django.db import transaction
from django.utils import timezone
from apps.donations.models import Donation, Claim
from apps.accounts.models import Organization
from .service import EmailNotificationService
from .models import NotificationLog
from django.contrib.gis.db.models.functions import Distance
from django.contrib.gis.measure import D
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def notify_matched_ngos(self, donation_id):
    try:
        donation = Donation.objects.get(id=donation_id)
        if donation.status != Donation.StatusChoices.AVAILABLE:
            return

        ngos = Organization.objects.filter(
            org_type__in=[Organization.OrgType.NGO, Organization.OrgType.BOTH],
            verification_status=Organization.VerificationStatus.VERIFIED,
            location__isnull=False
        ).exclude(
            verification_status=Organization.VerificationStatus.SUSPENDED
        )
        
        # Filter cooldown logic manually because Q complex queries can be tricky
        ngos = ngos.exclude(
            cooldown_until__gt=timezone.now()
        )

        ngos = ngos.annotate(
            distance=Distance('location', donation.location)
        ).filter(
            distance__lt=D(km=10)
        ).order_by('distance', '-reliability_score')[:5]

        service = EmailNotificationService()
        for ngo in ngos:
            service.send_donation_alert(ngo.user, donation)

    except Exception as exc:
        self.retry(exc=exc, countdown=30)

@shared_task(bind=True, max_retries=3)
def send_hold_reminders(self):
    try:
        now = timezone.now()
        threshold = now + timedelta(minutes=12)
        
        claims = Claim.objects.filter(
            status=Claim.StatusChoices.HOLD,
            hold_expires_at__range=(now, threshold),
            reminder_sent=False
        )

        service = EmailNotificationService()
        for claim in claims:
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim.id)
                if not claim.reminder_sent:
                    service.send_hold_expiry_reminder(claim.ngo.user, claim)
                    claim.reminder_sent = True
                    claim.save()
    except Exception as exc:
        self.retry(exc=exc, countdown=30)

@shared_task(bind=True, max_retries=3)
def send_pickup_reminders(self):
    try:
        now = timezone.now()
        start = now + timedelta(minutes=40)
        end = now + timedelta(minutes=50)

        claims = Claim.objects.filter(
            status=Claim.StatusChoices.CONFIRMED,
            donation__pickup_window_start__range=(start, end),
            pickup_reminder_sent=False
        ).select_related('donation', 'ngo', 'ngo__user')

        service = EmailNotificationService()
        for claim in claims:
            # We don't necessarily need tight select_for_update here since it's just a reminder,
            # but it is safer.
            with transaction.atomic():
                claim = Claim.objects.select_for_update().get(id=claim.id)
                if not claim.pickup_reminder_sent:
                    service.send_pickup_reminder(claim.ngo.user, claim)
                    claim.pickup_reminder_sent = True
                    claim.save()
    except Exception as exc:
        self.retry(exc=exc, countdown=30)

@shared_task(bind=True, max_retries=3)
def cleanup_old_records(self):
    try:
        threshold = timezone.now() - timedelta(days=30)
        deleted_count, _ = NotificationLog.objects.filter(created_at__lt=threshold).delete()
        logger.info(f"Cleaned up {deleted_count} old NotificationLog records.")
    except Exception as exc:
        self.retry(exc=exc, countdown=30)
