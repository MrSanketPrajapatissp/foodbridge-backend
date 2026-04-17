from django.http import StreamingHttpResponse
from rest_framework import views
from django.conf import settings
from apps.donations.models import Donation
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.exceptions import TokenError
from apps.accounts.models import User
import redis
import time
import json
import logging

logger = logging.getLogger(__name__)

class DonationStreamView(views.APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, id):
        token = request.query_params.get('token')
        if not token:
            return StreamingHttpResponse("Authentication token required", status=401)
            
        try:
            access_token = AccessToken(token)
            user_id = access_token['user_id']
            user = User.objects.get(id=user_id)
        except (TokenError, User.DoesNotExist):
            return StreamingHttpResponse("Invalid token", status=401)

        def event_stream():
            try:
                donation = Donation.objects.get(id=id)
            except Donation.DoesNotExist:
                yield "data: {\"error\": \"Donation not found\"}\n\n"
                return

            yield f"data: {json.dumps({'status': donation.status})}\n\n"

            r = redis.from_url(settings.REDIS_URL, decode_responses=True)
            pubsub = r.pubsub()
            channel = f"donation:{id}:status"
            pubsub.subscribe(channel)

            last_heartbeat = time.time()
            
            try:
                for message in pubsub.listen():
                    if message['type'] == 'message':
                        yield f"data: {message['data']}\n\n"
                    
                    if time.time() - last_heartbeat > 30:
                        yield ":heartbeat\n\n"
                        last_heartbeat = time.time()
            except GeneratorExit:
                pubsub.unsubscribe(channel)
            except Exception as e:
                logger.error(f"SSE stream error: {e}")
                pubsub.unsubscribe(channel)

        response = StreamingHttpResponse(event_stream(), content_type='text/event-stream')
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response
