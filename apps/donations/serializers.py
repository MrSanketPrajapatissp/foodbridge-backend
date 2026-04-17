from rest_framework import serializers
from .models import Donation, Claim, DonationPhoto, DonationEvent
from apps.accounts.serializers import OrganizationSerializer
from utils.geo import create_point

class DonationSerializer(serializers.ModelSerializer):
    donor = OrganizationSerializer(read_only=True)
    latitude = serializers.FloatField(write_only=True, required=True)
    longitude = serializers.FloatField(write_only=True, required=True)
    location_coordinates = serializers.SerializerMethodField(read_only=True)
    distance = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Donation
        fields = (
            'id', 'donor', 'food_type', 'quantity_servings', 'description',
            'special_instructions', 'address', 'pickup_window_start',
            'pickup_window_end', 'expires_at', 'status', 'created_at',
            'latitude', 'longitude', 'location_coordinates', 'distance'
        )
        read_only_fields = ('id', 'status', 'created_at', 'expires_at', 'distance')

    def get_location_coordinates(self, obj):
        if obj.location:
            return {'longitude': obj.location.x, 'latitude': obj.location.y}
        return None

    def get_distance(self, obj):
        if hasattr(obj, 'distance') and obj.distance:
            return obj.distance.km
        return None

    def create(self, validated_data):
        lat = validated_data.pop('latitude')
        lng = validated_data.pop('longitude')
        validated_data['location'] = create_point(lng, lat)
        return super().create(validated_data)

class ClaimSerializer(serializers.ModelSerializer):
    ngo = OrganizationSerializer(read_only=True)

    class Meta:
        model = Claim
        fields = ('id', 'donation', 'ngo', 'status', 'hold_expires_at', 'confirmed_at', 'cancelled_at', 'cancellation_reason', 'created_at')
        read_only_fields = ('id', 'status', 'hold_expires_at', 'confirmed_at', 'cancelled_at', 'created_at')

class DonationEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = DonationEvent
        fields = ('id', 'donation', 'event_type', 'actor', 'timestamp', 'metadata')

class DonationPhotoSerializer(serializers.ModelSerializer):
    class Meta:
        model = DonationPhoto
        fields = ('id', 'donation', 'photo', 'photo_type', 'uploaded_at', 'file_size_bytes', 'is_flagged')
        read_only_fields = ('id', 'uploaded_at', 'is_flagged', 'file_size_bytes')
