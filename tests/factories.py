import factory
from django.utils import timezone
from apps.accounts.models import User, Organization
from apps.donations.models import Donation, Claim
from apps.verifications.models import PickupVerification
from django.contrib.gis.geos import Point
from datetime import timedelta

class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
    
    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.Sequence(lambda n: f'user{n}@example.com')
    phone = factory.Sequence(lambda n: f'+1555555{n:04d}')
    user_type = 'DONOR'

class OrganizationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Organization
        
    user = factory.SubFactory(UserFactory)
    name = factory.Faker('company')
    org_type = 'DONOR'
    address = factory.Faker('address')
    location = Point(12.9716, 77.5946, srid=4326) # Bangalore coords approx
    verification_status = 'VERIFIED'

class DonationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Donation
        
    donor = factory.SubFactory(OrganizationFactory)
    food_type = "Assorted Meals"
    quantity_servings = 10
    location = Point(12.9716, 77.5946, srid=4326)
    address = "123 Main St"
    pickup_window_start = factory.LazyFunction(lambda: timezone.now() + timedelta(hours=1))
    pickup_window_end = factory.LazyFunction(lambda: timezone.now() + timedelta(hours=3))

class ClaimFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Claim
        
    donation = factory.SubFactory(DonationFactory)
    ngo = factory.SubFactory(OrganizationFactory, org_type='NGO')
    hold_expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(minutes=30))

class PickupVerificationFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PickupVerification
    claim = factory.SubFactory(ClaimFactory)
