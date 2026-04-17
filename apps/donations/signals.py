from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Donation
from apps.realtime.publisher import publish_donation_status

@receiver(post_save, sender=Donation)
def handle_donation_save(sender, instance, **kwargs):
    publish_donation_status(
        donation_id=instance.id,
        status=instance.status,
        extra={'quantity_servings': instance.quantity_servings}
    )
