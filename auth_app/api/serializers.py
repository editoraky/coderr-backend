from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers

from profile_app.models import Profile

User = get_user_model()


class RegistrationSerializer(serializers.ModelSerializer):
    """Validates and creates a new user from the registration payload."""

    repeated_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'repeated_password', 'type']
        extra_kwargs = {
            'password': {'write_only': True},
            'email': {'required': True},
        }

    def validate(self, attrs):
            """Ensure the two password fields match."""
            if attrs['password'] != attrs['repeated_password']:
                raise serializers.ValidationError(
                    {'repeated_password': 'Passwords do not match.'}
                )
            return attrs

    def create(self, validated_data):
        """Create the user with a hashed password and an empty profile."""
        validated_data.pop('repeated_password')
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password'],
            type=validated_data['type'],
        )
        Profile.objects.create(user=user)
        return user

class LoginSerializer(serializers.Serializer):
    """Validates username and password credentials for login."""

    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        """Authenticate the credentials and attach the user."""
        user = authenticate(
            username=attrs['username'], password=attrs['password']
        )
        if user is None:
            raise serializers.ValidationError('Invalid credentials.')
        attrs['user'] = user
        return attrs