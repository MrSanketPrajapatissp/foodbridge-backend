from django.urls import path
from .views import VerifyOTPView

urlpatterns = [
    path('otp/verify/', VerifyOTPView.as_view(), name='verify_otp'),
]
