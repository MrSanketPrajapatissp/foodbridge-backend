import pytest
pytestmark = pytest.mark.django_db
import pytest
from freezegun import freeze_time
from django.utils import timezone
from datetime import timedelta
from apps.donations.tasks import detect_no_shows
from apps.donations.models import Claim, Donation, DonationEvent
from apps.verifications.models import PickupVerification
from tests.factories import ClaimFactory, DonationFactory
from decimal import Decimal

@pytest.mark.django_db
def test_no_shows_task():
    donation = DonationFactory(
        status='CONFIRMED',
        pickup_window_start=timezone.now() - timedelta(hours=1),
        pickup_window_end=timezone.now() - timedelta(minutes=20)
    )
    claim = ClaimFactory(donation=donation, status='CONFIRMED')
    PickupVerification.objects.create(claim=claim) # No verified_at date
    
    initial_strike = claim.ngo.strike_count
    
    with freeze_time(timezone.now()):
        detect_no_shows()
        
        claim.refresh_from_db()
        donation.refresh_from_db()
        
        assert claim.status == 'NO_SHOW'
        assert donation.status == 'NO_SHOW'
        assert claim.ngo.strike_count == initial_strike + Decimal('1.0')
        
        events = DonationEvent.objects.filter(donation=donation)
        event_types = [e.event_type for e in events]
        assert 'NO_SHOW' in event_types
        assert 'STRIKE_APPLIED' in event_types
