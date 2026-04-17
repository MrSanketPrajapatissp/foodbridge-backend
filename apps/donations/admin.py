from django.contrib import admin
from .models import Donation, Claim, DonationPhoto, DonationEvent

admin.site.register(Donation)
admin.site.register(Claim)
admin.site.register(DonationPhoto)
admin.site.register(DonationEvent)
