"""Serializers for the profile endpoints.

Three representations, because the API spec requires three response shapes:
- ProfileDetailSerializer: full data incl. email + created_at (GET/PATCH).
- BusinessProfileSerializer: list shape without email/created_at.
- CustomerProfileSerializer: list shape with uploaded_at instead of created_at.
"""
from rest_framework import serializers

from profile_app.models import Profile


class ProfileDetailSerializer(serializers.ModelSerializer):
    """Full profile data for GET and PATCH /api/profile/{pk}/.

    The fields from the linked user (user, username, type) are read-only;
    email is writable and is written back onto the user in update(). All
    remaining fields live on the Profile.
    """

    user = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    type = serializers.CharField(source='user.type', read_only=True)
    email = serializers.EmailField(source='user.email')

    class Meta:
        model = Profile
        fields = [
            'user', 'username', 'first_name', 'last_name', 'file',
            'location', 'tel', 'description', 'working_hours',
            'type', 'email', 'created_at',
        ]
        read_only_fields = ['created_at']

    def update(self, instance, validated_data):
        """Write email onto the user, all remaining fields onto the profile."""
        user_data = validated_data.pop('user', {})
        new_email = user_data.get('email')
        if new_email is not None:
            instance.user.email = new_email
            instance.user.save()
        return super().update(instance, validated_data)


class BusinessProfileSerializer(serializers.ModelSerializer):
    """List representation of a business user (without email/created_at)."""

    user = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    type = serializers.CharField(source='user.type', read_only=True)

    class Meta:
        model = Profile
        fields = [
            'user', 'username', 'first_name', 'last_name', 'file',
            'location', 'tel', 'description', 'working_hours', 'type',
        ]


class CustomerProfileSerializer(serializers.ModelSerializer):
    """List representation of a customer (uploaded_at instead of
    created_at)."""

    user = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    type = serializers.CharField(source='user.type', read_only=True)
    uploaded_at = serializers.DateTimeField(
        source='created_at', read_only=True
    )

    class Meta:
        model = Profile
        fields = [
            'user', 'username', 'first_name', 'last_name',
            'file', 'uploaded_at', 'type',
        ]