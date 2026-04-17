from rest_framework import serializers

class OTPVerifySerializer(serializers.Serializer):
    donation_id = serializers.IntegerField()
    otp = serializers.CharField(max_length=6)
