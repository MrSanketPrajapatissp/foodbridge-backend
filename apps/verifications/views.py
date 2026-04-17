from rest_framework import views, status, parsers
from rest_framework.response import Response
from django.db import transaction
from django.utils import timezone
from .serializers import OTPVerifySerializer
from .models import PickupVerification
from apps.donations.models import Claim, Donation, DonationEvent, DonationPhoto
from apps.accounts.permissions import IsVerifiedNGO
from utils.storage import calculate_file_hash
from datetime import timedelta

class VerifyOTPView(views.APIView):
    permission_classes = [IsVerifiedNGO]

    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        donation_id = serializer.validated_data['donation_id']
        otp = serializer.validated_data['otp']

        with transaction.atomic():
            try:
                claim = Claim.objects.select_for_update().get(
                    donation_id=donation_id,
                    status=Claim.StatusChoices.CONFIRMED,
                    ngo=request.user.organization
                )
                verification = claim.verification
            except (Claim.DoesNotExist, getattr(PickupVerification, 'DoesNotExist', Exception)):
                return Response({'detail': 'Valid claim not found'}, status=status.HTTP_404_NOT_FOUND)

            if verification.is_locked():
                return Response({'detail': 'Maximum attempts reached'}, status=status.HTTP_400_BAD_REQUEST)
            if verification.is_expired():
                return Response({'detail': 'OTP has expired'}, status=status.HTTP_400_BAD_REQUEST)

            if verification.verify_otp(otp):
                verification.verified_by = request.user
                verification.save()
                
                claim.donation.status = Donation.StatusChoices.PICKED_UP
                claim.donation.save()
                
                DonationEvent.log(claim.donation, DonationEvent.EventTypeChoices.OTP_VERIFIED, actor=request.user)
                DonationEvent.log(claim.donation, DonationEvent.EventTypeChoices.PICKED_UP, actor=request.user)
                
                from apps.notifications.service import EmailNotificationService
                EmailNotificationService().send_pickup_confirmed(claim.donation.donor.user, claim)

                return Response({'status': 'verified'})
            else:
                DonationEvent.log(claim.donation, DonationEvent.EventTypeChoices.OTP_FAILED, actor=request.user)
                return Response({'detail': 'Invalid OTP'}, status=status.HTTP_400_BAD_REQUEST)

class PhotoUploadView(views.APIView):
    permission_classes = [IsVerifiedNGO]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]

    def post(self, request):
        file_obj = request.data.get('photo')
        donation_id = request.data.get('donation_id')
        
        if not file_obj or not donation_id:
            return Response({'detail': 'Photo and donation_id are required'}, status=status.HTTP_400_BAD_REQUEST)

        if file_obj.size > 5 * 1024 * 1024:
            return Response({'detail': 'File size exceeds 5MB limit'}, status=status.HTTP_400_BAD_REQUEST)
            
        allowed_types = ['image/jpeg', 'image/png', 'image/webp']
        if file_obj.content_type not in allowed_types:
            return Response({'detail': 'Given file is not an allowed image format'}, status=status.HTTP_400_BAD_REQUEST)

        file_hash = calculate_file_hash(file_obj)
        
        # Check 7 day duplicate
        recent_duplicate = DonationPhoto.objects.filter(
            photo_hash=file_hash,
            uploaded_at__gte=timezone.now() - timedelta(days=7)
        ).exists()
        
        if recent_duplicate:
            return Response({'detail': 'Duplicate photo detected within 7 days'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            donation = Donation.objects.get(id=donation_id)
        except Donation.DoesNotExist:
            return Response({'detail': 'Donation not found'}, status=status.HTTP_404_NOT_FOUND)

        photo = DonationPhoto.objects.create(
            donation=donation,
            photo=file_obj,
            photo_hash=file_hash,
            file_size_bytes=file_obj.size,
            uploaded_by=request.user
        )

        return Response({'status': 'uploaded', 'id': photo.id}, status=status.HTTP_201_CREATED)
