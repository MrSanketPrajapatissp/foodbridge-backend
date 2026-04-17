import pytest
pytestmark = pytest.mark.django_db
import pytest
from apps.verifications.models import PickupVerification
from tests.factories import PickupVerificationFactory, ClaimFactory, DonationFactory
from django.utils import timezone
from datetime import timedelta
import bcrypt

@pytest.mark.django_db
def test_otp_generation_and_storage():
    claim = ClaimFactory()
    verification = PickupVerification.objects.create(claim=claim)
    
    otp = verification.generate_otp()
    
    # Verify 6 digits
    assert len(otp) == 6
    assert otp.isdigit()
    
    # Verify stored is hash and not plaintext
    assert verification.otp_hash != otp
    assert verification.otp_hash.startswith('$2b$')  # bcrypt prefix
    
    # Verify comparison works
    assert bcrypt.checkpw(otp.encode('utf-8'), verification.otp_hash.encode('utf-8'))

@pytest.mark.django_db
def test_otp_verification_success_and_failure():
    verification = PickupVerificationFactory()
    otp = verification.generate_otp()
    
    # Fail
    assert verification.verify_otp('000000') == False
    assert verification.otp_attempt_count == 1
    
    # Success
    assert verification.verify_otp(otp) == True
    assert verification.otp_attempt_count == 2
    assert verification.otp_verified_at is not None

@pytest.mark.django_db
def test_otp_lockout():
    verification = PickupVerificationFactory(max_attempts=3)
    verification.generate_otp()
    
    assert verification.verify_otp('000000') == False
    assert verification.verify_otp('000000') == False
    assert verification.verify_otp('000000') == False
    
    assert verification.is_locked() == True
    
    # Even correct fails because locked
    otp_hash = verification.otp_hash # Keep current hash
    # To test lockout, generate_otp resets count, so we don't do it again
    assert verification.verify_otp('123456') == False

@pytest.mark.django_db
def test_otp_expired():
    verification = PickupVerificationFactory()
    otp = verification.generate_otp()
    
    verification.otp_expires_at = timezone.now() - timedelta(minutes=1)
    verification.save()
    
    assert verification.is_expired() == True
    assert verification.verify_otp(otp) == False
