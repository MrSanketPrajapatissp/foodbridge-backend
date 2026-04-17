import json
import redis
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

def get_redis_client():
    return redis.from_url(settings.REDIS_URL, decode_responses=True)

def publish_donation_status(donation_id, status, extra={}):
    """
    Publishes donation status updates to Redis.
    """
    try:
        r = get_redis_client()
        channel = f"donation:{donation_id}:status"
        payload = {
            'donation_id': donation_id,
            'status': status,
            **extra
        }
        r.publish(channel, json.dumps(payload))
    except Exception as e:
        logger.error(f"Failed to publish SSE message for donation {donation_id}: {e}")
