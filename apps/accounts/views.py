from rest_framework import status, generics, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.db import transaction
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User, Organization
from .serializers import UserSerializer, OrganizationSerializer, RegisterSerializer
from .permissions import IsAdmin
from utils.geo import create_point
import datetime
from django.db import connections
from django.conf import settings
import redis

class RegisterView(views.APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            phone=data['phone'],
            user_type=data['user_type'],
            is_profile_complete=True
        )

        location = create_point(data.get('longitude'), data.get('latitude'))

        org = Organization.objects.create(
            user=user,
            name=data['org_name'],
            org_type=data['org_type'],
            address=data.get('address', ''),
            city=data.get('city', ''),
            location=location,
            verification_status=Organization.VerificationStatus.VERIFIED if user.is_donor() else Organization.VerificationStatus.PENDING
        )

        refresh = RefreshToken.for_user(user)
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': UserSerializer(user).data,
            'organization': OrganizationSerializer(org).data
        }, status=status.HTTP_201_CREATED)

class LoginView(views.APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        if user:
            refresh = RefreshToken.for_user(user)
            response_data = {
                'refresh': str(refresh),
                'access': str(refresh.access_token),
                'user': UserSerializer(user).data,
            }
            if hasattr(user, 'organization'):
                response_data['organization'] = OrganizationSerializer(user.organization).data
            return Response(response_data)
        return Response({'detail': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

class ProfileView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        data = {
            'user': UserSerializer(user).data,
        }
        if hasattr(user, 'organization'):
            data['organization'] = OrganizationSerializer(user.organization).data
        return Response(data)

class LogoutView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(status=status.HTTP_205_RESET_CONTENT)
        except Exception:
            return Response(status=status.HTTP_400_BAD_REQUEST)

class PendingOrganizationsView(generics.ListAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        return Organization.objects.filter(verification_status=Organization.VerificationStatus.PENDING)

class OrganizationVerifyView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request, id):
        try:
            org = Organization.objects.get(id=id)
        except Organization.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        org.verification_status = Organization.VerificationStatus.VERIFIED
        org.verified_at = datetime.datetime.now()
        org.verified_by = request.user
        org.save()
        # TODO: call Email notification service (done in tasks/signals or explicitly later)
        # Assuming notifications app exists, we can import it, but to prevent circular deps, we can leave it for celery or do it cleanly.
        from apps.notifications.service import EmailNotificationService
        EmailNotificationService.send_verification_approved(org.user, org)
        return Response({'status': 'verified'})

class OrganizationRejectView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request, id):
        try:
            org = Organization.objects.get(id=id)
        except Organization.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        org.verification_status = Organization.VerificationStatus.REJECTED
        org.save()
        return Response({'status': 'rejected'})

class OrganizationSuspendView(views.APIView):
    permission_classes = [IsAdmin]

    def post(self, request, id):
        try:
            org = Organization.objects.get(id=id)
        except Organization.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
        org.verification_status = Organization.VerificationStatus.SUSPENDED
        org.save()
        return Response({'status': 'suspended'})

class HealthCheckView(views.APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        db_connected = False
        try:
            connections['default'].cursor()
            db_connected = True
        except Exception:
            pass
            
        redis_connected = False
        try:
            r = redis.from_url(settings.REDIS_URL)
            r.ping()
            redis_connected = True
        except Exception:
            pass

        return Response({
            'status': 'ok' if db_connected and redis_connected else 'degraded',
            'database_connected': db_connected,
            'redis_connected': redis_connected,
            'timestamp': datetime.datetime.now().isoformat(),
            'environment': settings.ENVIRONMENT
        })
