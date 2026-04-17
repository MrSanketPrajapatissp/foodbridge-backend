import os
import sys

# Ensure GDAL DLL directory is added before anything else is imported by pytest
OSGEO_PATH = r'C:\Users\USER\AppData\Local\Programs\OSGeo4W'
if hasattr(os, 'add_dll_directory'):
    try:
        os.add_dll_directory(os.path.join(OSGEO_PATH, 'bin'))
    except Exception:
        pass
os.environ['PATH'] = os.environ.get('PATH', '') + ';' + os.path.join(OSGEO_PATH, 'bin')

import ctypes
try:
    ctypes.CDLL(os.path.join(OSGEO_PATH, 'bin', 'sqlite3.dll'))
    ctypes.CDLL(os.path.join(OSGEO_PATH, 'bin', 'gdal312.dll'))
except Exception:
    pass

import pytest
from rest_framework.test import APIClient
from .factories import UserFactory, OrganizationFactory, DonationFactory, ClaimFactory, PickupVerificationFactory

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def donor_user():
    return UserFactory(user_type='DONOR')

@pytest.fixture
def donor_org(donor_user):
    return OrganizationFactory(user=donor_user, org_type='DONOR', verification_status='VERIFIED')

@pytest.fixture
def ngo_user():
    return UserFactory(user_type='NGO')

@pytest.fixture
def ngo_org(ngo_user):
    return OrganizationFactory(user=ngo_user, org_type='NGO', verification_status='VERIFIED')

@pytest.fixture
def admin_user():
    return UserFactory(user_type='ADMIN', is_staff=True, is_superuser=True)

@pytest.fixture
def authenticated_ngo_client(api_client, ngo_user):
    api_client.force_authenticate(user=ngo_user)
    return api_client

@pytest.fixture
def authenticated_donor_client(api_client, donor_user):
    api_client.force_authenticate(user=donor_user)
    return api_client

@pytest.fixture
def available_donation(donor_org):
    return DonationFactory(donor=donor_org, status='AVAILABLE')

@pytest.fixture
def claim_hold(available_donation, ngo_org):
    available_donation.status = 'CLAIMED'
    available_donation.save()
    claim = ClaimFactory(donation=available_donation, ngo=ngo_org, status='HOLD')
    return claim
