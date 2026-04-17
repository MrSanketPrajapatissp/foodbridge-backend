import pytest
pytestmark = pytest.mark.django_db
import pytest
from freezegun import freeze_time
from django.utils import timezone
from datetime import timedelta
from apps.donations.tasks import expire_claim_holds
from apps.donations.models import Claim, Donation, DonationEvent
from tests.factories import ClaimFactory
from decimal import Decimal

@pytest.mark.django_db
def test_expire_holds_task():
    claim = ClaimFactory(status='HOLD')
    donation = claim.donation
    donation.status = 'CLAIMED'
    donation.save()
    
    initial_strike = claim.ngo.strike_count
    
    with freeze_time(claim.hold_expires_at + timedelta(minutes=1)):
        # Run task
        expire_claim_holds()
        
        claim.refresh_from_db()
        donation.refresh_from_db()
        
        assert claim.status == 'EXPIRED'
        assert donation.status == 'AVAILABLE'
        assert claim.ngo.strike_count == initial_strike + Decimal('0.25')
        
        events = DonationEvent.objects.filter(donation=donation)
        event_types = [e.event_type for e in events]
        assert 'HOLD_EXPIRED' in event_types
        assert 'STRIKE_APPLIED' in event_types
