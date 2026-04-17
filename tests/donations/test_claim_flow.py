import pytest
pytestmark = pytest.mark.django_db
import pytest
from django.urls import reverse
from rest_framework import status
from apps.donations.models import Donation, Claim, DonationEvent
from apps.accounts.models import User
import json
from unittest.mock import patch

@pytest.mark.django_db
@patch('apps.notifications.service.EmailNotificationService.send_donation_alert')
@patch('apps.notifications.service.EmailNotificationService.send_otp_to_donor')
def test_complete_claim_flow(mock_send_otp, mock_send_alert, api_client, donor_user, ngo_user):
    # Donor logs in
    api_client.force_authenticate(user=donor_user)
    
    # 1. Donor Creates Donation
    url = reverse('donation_list_create')
    payload = {
        "food_type": "10 Pizzas",
        "quantity_servings": 40,
        "description": "Leftover from event",
        "latitude": 12.9716,
        "longitude": 77.5946,
        "address": "123 Event Hall",
        "pickup_window_start": "2030-01-01T10:00:00Z",
        "pickup_window_end": "2030-01-01T12:00:00Z"
    }
    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == status.HTTP_201_CREATED
    donation_id = response.data['id']
    
    donation = Donation.objects.get(id=donation_id)
    assert donation.status == 'AVAILABLE'
    
    events = DonationEvent.objects.filter(donation=donation)
    assert events.count() == 1
    assert events.first().event_type == 'CREATED'
    
    # NGO logs in
    api_client.force_authenticate(user=ngo_user)
    
    # 2. NGO Claims Donation
    claim_url = reverse('donation_claim', kwargs={'id': donation_id})
    response = api_client.post(claim_url)
    assert response.status_code == status.HTTP_201_CREATED
    
    donation.refresh_from_db()
    assert donation.status == 'CLAIMED'
    claim = Claim.objects.get(donation=donation)
    assert claim.status == 'HOLD'
    
    # 3. NGO Confirms Pickup
    confirm_url = reverse('donation_confirm', kwargs={'id': donation_id})
    response = api_client.post(confirm_url)
    assert response.status_code == status.HTTP_200_OK
    
    donation.refresh_from_db()
    assert donation.status == 'CONFIRMED'
    claim.refresh_from_db()
    assert claim.status == 'CONFIRMED'
    
    assert mock_send_otp.called
    
    # Fetch OTP from the mock call or generate flow
    verification = claim.verification
    
    # We generated the OTP and sent it. Let's force an OTP just for testing the verify endpoint
    # Or just use the one we know the hash of (we have to mock or overwrite it to know the plaintext)
    
    otp = verification.generate_otp() # Will generate a new one, but that's fine for testing the verify endpoint
    
    # 4. Verification Endpoint
    verify_url = reverse('verify_otp')
    response = api_client.post(verify_url, data={
        'donation_id': donation.id,
        'otp': otp
    }, format='json')
    
    assert response.status_code == status.HTTP_200_OK
    
    donation.refresh_from_db()
    assert donation.status == 'PICKED_UP'
    
    # Verify Audit Trail
    events = DonationEvent.objects.filter(donation=donation).order_by('timestamp')
    event_types = [e.event_type for e in events]
    assert 'CREATED' in event_types
    assert 'CLAIMED' in event_types
    assert 'CONFIRMED' in event_types
    assert 'OTP_VERIFIED' in event_types
    assert 'PICKED_UP' in event_types
