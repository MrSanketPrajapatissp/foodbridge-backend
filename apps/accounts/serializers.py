from rest_framework import serializers
from .models import User, Organization
from utils.geo import create_point

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'phone', 'user_type', 'whatsapp_number', 'is_profile_complete')
        read_only_fields = ('id', 'user_type', 'is_profile_complete')

class OrganizationSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(write_only=True, required=False)
    longitude = serializers.FloatField(write_only=True, required=False)
    location_coordinates = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = (
            'id', 'name', 'description', 'org_type', 'address', 'city',
            'verification_status', 'reliability_score', 'strike_count',
            'cooldown_until', 'total_donations_given', 'total_pickups_completed',
            'latitude', 'longitude', 'location_coordinates'
        )
        read_only_fields = ('id', 'verification_status', 'reliability_score', 'strike_count')

    def get_location_coordinates(self, obj):
        if obj.location:
            return {'longitude': obj.location.x, 'latitude': obj.location.y}
        return None

class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField()
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    phone = serializers.CharField()
    user_type = serializers.ChoiceField(choices=User.UserType.choices)

    org_name = serializers.CharField()
    org_type = serializers.ChoiceField(choices=Organization.OrgType.choices)
    address = serializers.CharField(required=False, default='')
    city = serializers.CharField(required=False, default='')
    latitude = serializers.FloatField(required=False)
    longitude = serializers.FloatField(required=False)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("A user with that username already exists.")
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with that email already exists.")
        return value

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError("A user with that phone already exists.")
        return value
