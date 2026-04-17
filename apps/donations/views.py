from rest_framework import generics, status, views
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction
from django.contrib.gis.db.models.functions import Distance
from .models import Donation, Claim, DonationEvent
from .serializers import DonationSerializer, ClaimSerializer, DonationEventSerializer
from apps.accounts.permissions import IsDonor, IsVerifiedNGO, IsOwnerOrAdmin
from apps.verifications.models import PickupVerification
import datetime

class DonationListCreateView(generics.ListCreateAPIView):
    serializer_class = DonationSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsDonor()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if getattr(user, 'user_type', None) == 'DONOR':
            return Donation.objects.filter(donor__user=user)
        elif getattr(user, 'user_type', None) in ['NGO', 'VOLUNTEER']:
            if getattr(user, 'organization', None) and user.organization.location:
                return Donation.objects.filter(status=Donation.StatusChoices.AVAILABLE) \
                    .annotate(distance=Distance('location', user.organization.location)) \
                    .filter(distance__lte=10000) \
                    .order_by('distance')
            return Donation.objects.none()
        return Donation.objects.all()

    def perform_create(self, serializer):
        donation = serializer.save(donor=self.request.user.organization)
        DonationEvent.log(donation, DonationEvent.EventTypeChoices.CREATED, actor=self.request.user)
        # Queue task
        from apps.notifications.tasks import notify_matched_ngos
        notify_matched_ngos.delay(donation.id)

class DonationDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = DonationSerializer
    queryset = Donation.objects.all()
    
    def get_permissions(self):
        if self.request.method in ['PUT', 'PATCH']:
            # Only donor can update
            return [IsDonor(), IsOwnerOrAdmin()]
        return [IsAuthenticated()]

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        if instance.status != Donation.StatusChoices.AVAILABLE:
            return Response({"detail": "Cannot modify donation that is not available"}, status=status.HTTP_400_BAD_REQUEST)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(serializer.data)


class ClaimDonationView(views.APIView):
    permission_classes = [IsVerifiedNGO]

    def post(self, request, id):
        with transaction.atomic():
            try:
                donation = Donation.objects.select_for_update().get(id=id)
            except Donation.DoesNotExist:
                return Response(status=status.HTTP_404_NOT_FOUND)

            if donation.status != Donation.StatusChoices.AVAILABLE:
                return Response({'detail': 'Donation is not available'}, status=status.HTTP_400_BAD_REQUEST)

            donation.status = Donation.StatusChoices.CLAIMED
            donation.save()

            claim = Claim.objects.create(
                donation=donation,
                ngo=request.user.organization,
                status=Claim.StatusChoices.HOLD
            )

            PickupVerification.objects.create(claim=claim)

            DonationEvent.log(donation, DonationEvent.EventTypeChoices.CLAIMED, actor=request.user)

            return Response(ClaimSerializer(claim).data, status=status.HTTP_201_CREATED)

class ConfirmClaimView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        with transaction.atomic():
            try:
                donation = Donation.objects.select_for_update().get(id=id)
                claim = Claim.objects.get(donation=donation, status=Claim.StatusChoices.HOLD)
            except (Donation.DoesNotExist, Claim.DoesNotExist):
                return Response({'detail': 'Active claim not found'}, status=status.HTTP_404_NOT_FOUND)

            if claim.ngo.user != request.user:
                return Response(status=status.HTTP_403_FORBIDDEN)

            claim.confirm()

            verification = getattr(claim, 'verification', None)
            if verification:
                otp = verification.generate_otp()
                DonationEvent.log(donation, DonationEvent.EventTypeChoices.CONFIRMED, actor=request.user)
                DonationEvent.log(donation, DonationEvent.EventTypeChoices.OTP_SENT, actor=request.user)
                
                from apps.notifications.service import EmailNotificationService
                EmailNotificationService().send_otp_to_donor(donation.donor.user, otp, claim)

            return Response({'status': 'confirmed'})


class CancelDonationView(views.APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, id):
        with transaction.atomic():
            try:
                donation = Donation.objects.select_for_update().get(id=id)
            except Donation.DoesNotExist:
                return Response(status=status.HTTP_404_NOT_FOUND)

            if request.user == donation.donor.user:
                if donation.status in [Donation.StatusChoices.AVAILABLE, Donation.StatusChoices.CLAIMED, Donation.StatusChoices.CONFIRMED]:
                    claim = donation.get_active_claim()
                    if claim:
                        claim.cancel(reason="Cancelled by donor")
                    donation.status = Donation.StatusChoices.CANCELLED
                    donation.save()
                    DonationEvent.log(donation, DonationEvent.EventTypeChoices.CANCELLED, actor=request.user)
                    return Response({'status': 'cancelled'})
            elif getattr(request.user, 'organization', None):
                claim = donation.get_active_claim()
                if claim and claim.ngo == request.user.organization:
                    claim.cancel(reason="Cancelled by NGO")
                    # Restores donation to available correctly via claim.cancel() logic
                    DonationEvent.log(donation, DonationEvent.EventTypeChoices.CANCELLED, actor=request.user)
                    
                    from apps.notifications.tasks import notify_matched_ngos
                    notify_matched_ngos.delay(donation.id)
                    return Response({'status': 'cancelled claim and reset donation'})

            return Response({'detail': 'Cannot cancel this donation'}, status=status.HTTP_400_BAD_REQUEST)

class DonationEventsView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = DonationEventSerializer

    def get_queryset(self):
        donation_id = self.kwargs['id']
        return DonationEvent.objects.filter(donation_id=donation_id).order_by('timestamp')
