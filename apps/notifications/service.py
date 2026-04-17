from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from .models import NotificationLog
import logging

logger = logging.getLogger(__name__)

class EmailNotificationService:
    @classmethod
    def _create_log(cls, recipient, subject, message_body):
        channel = NotificationLog.ChannelChoices.CONSOLE if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend' else NotificationLog.ChannelChoices.EMAIL
        return NotificationLog.objects.create(
            recipient=recipient,
            channel=channel,
            subject=subject,
            message_body=message_body
        )

    @classmethod
    def _send(cls, log_instance, html_message=None):
        try:
            send_mail(
                subject=log_instance.subject,
                message=log_instance.message_body,
                from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'noreply@foodbridge.local'),
                recipient_list=[log_instance.recipient.get_notification_email()],
                fail_silently=False,
                html_message=html_message
            )
            log_instance.status = NotificationLog.StatusChoices.SENT
            log_instance.sent_at = timezone.now()
            log_instance.save()
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {log_instance.recipient.email}: {e}")
            log_instance.status = NotificationLog.StatusChoices.FAILED
            log_instance.error_message = str(e)
            log_instance.failed_at = timezone.now()
            log_instance.save()
            return False

    def send_donation_alert(self, ngo_user, donation):
        subject = f"New Donation Available near you: {donation.food_type}"
        message = f"""
        Hello {ngo_user.organization.name},

        A new donation matching your location is available!
        
        Food: {donation.food_type} ({donation.quantity_servings} servings)
        Pickup Window: {donation.pickup_window_start.strftime("%Y-%m-%d %H:%M")} to {donation.pickup_window_end.strftime("%Y-%m-%d %H:%M")}
        
        Login to claim this donation.
        """
        log = self._create_log(ngo_user, subject, message)
        self._send(log)

    def send_otp_to_donor(self, donor_user, otp, claim):
        subject = f"Pickup Confirmation OTP for {claim.donation.food_type}"
        message = f"""
========================================
           FOODBRIDGE OTP               
========================================
Hello {donor_user.organization.name},

Please share this OTP with {claim.ngo.name} when they arrive for pickup.

OTP: {otp}

Valid until: {claim.donation.pickup_window_end.strftime("%H:%M")}
========================================
        """
        log = self._create_log(donor_user, subject, message)
        self._send(log)

    def send_hold_expiry_reminder(self, ngo_user, claim):
        subject = f"Urgent: Claim Hold Expiring Soon for {claim.donation.food_type}"
        message = f"""
        Hello {ngo_user.organization.name},

        Your hold on {claim.donation.food_type} will expire in 10 minutes.
        Please confirm the pickup to secure the donation.
        """
        log = self._create_log(ngo_user, subject, message)
        self._send(log)

    def send_pickup_reminder(self, ngo_user, claim):
        subject = f"Reminder: Upcoming Pickup for {claim.donation.food_type}"
        message = f"""
        Hello {ngo_user.organization.name},

        This is a reminder for your confirmed pickup of {claim.donation.food_type}.
        Address: {claim.donation.address}
        Time: {claim.donation.pickup_window_start.strftime("%H:%M")} - {claim.donation.pickup_window_end.strftime("%H:%M")}
        """
        log = self._create_log(ngo_user, subject, message)
        self._send(log)

    def send_no_show_notification(self, donor_user, donation):
        subject = f"Update: NGO No Show for {donation.food_type}"
        message = f"""
        Hello {donor_user.organization.name},

        Unfortunately, the NGO did not arrive for the scheduled pickup of {donation.food_type}.
        The donation has been marked as NO_SHOW. The NGO has received a strike.
        """
        log = self._create_log(donor_user, subject, message)
        self._send(log)

    def send_pickup_confirmed(self, donor_user, claim):
        subject = f"Success: Pickup completed for {claim.donation.food_type}"
        message = f"""
        Hello {donor_user.organization.name},

        The pickup for {claim.donation.food_type} has been successfully verified!
        Thank you for contributing to FoodBridge.
        """
        log = self._create_log(donor_user, subject, message)
        self._send(log)

    def send_verification_approved(self, org_user, organization):
        subject = f"Congratulations! {organization.name} is now Verified"
        message = f"""
        Hello {org_user.username},

        Your organization {organization.name} has been verified by the Admin team!
        You can now participate fully on the FoodBridge platform.
        """
        log = self._create_log(org_user, subject, message)
        self._send(log)
