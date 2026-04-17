from django.urls import path
from .views import (
    DonationListCreateView, 
    DonationDetailView, 
    ClaimDonationView, 
    ConfirmClaimView, 
    CancelDonationView,
    DonationEventsView
)
from apps.realtime.views import DonationStreamView

urlpatterns = [
    path('', DonationListCreateView.as_view(), name='donation_list_create'),
    path('<int:id>/', DonationDetailView.as_view(), name='donation_detail'),
    path('<int:id>/claim/', ClaimDonationView.as_view(), name='donation_claim'),
    path('<int:id>/confirm/', ConfirmClaimView.as_view(), name='donation_confirm'),
    path('<int:id>/cancel/', CancelDonationView.as_view(), name='donation_cancel'),
    path('<int:id>/events/', DonationEventsView.as_view(), name='donation_events'),
    path('<int:id>/stream/', DonationStreamView.as_view(), name='donation_stream'),
]
