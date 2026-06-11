"""
Serializer für die Profile-Endpoints.

Drei Darstellungen, weil die API-Doku drei unterschiedliche
Antwort-Formen verlangt:
- ProfileDetailSerializer: volle Daten inkl. email + created_at (GET/PATCH).
- BusinessProfileSerializer: Listenform ohne email/created_at.
- CustomerProfileSerializer: Listenform mit uploaded_at statt created_at.
"""
from rest_framework import serializers

from profile_app.models import Profile


class ProfileDetailSerializer(serializers.ModelSerializer):
    """Vollständige Profildaten für GET und PATCH /api/profile/{pk}/.

    Die Felder aus dem verknüpften User (user, username, type) sind
    nur lesbar; email ist schreibbar und wird in update() auf den
    User zurückgeschrieben. Alle übrigen Felder liegen am Profile.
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
        """Schreibt email auf den User, alle übrigen Felder aufs Profile."""
        user_data = validated_data.pop('user', {})
        new_email = user_data.get('email')
        if new_email is not None:
            instance.user.email = new_email
            instance.user.save()
        return super().update(instance, validated_data)


class BusinessProfileSerializer(serializers.ModelSerializer):
    """Listendarstellung eines Geschäftsnutzers (ohne email/created_at)."""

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
    """Listendarstellung eines Kunden (uploaded_at statt created_at)."""

    user = serializers.IntegerField(source='user.id', read_only=True)
    username = serializers.CharField(source='user.username', read_only=True)
    type = serializers.CharField(source='user.type', read_only=True)
    uploaded_at = serializers.DateTimeField(source='created_at', read_only=True)

    class Meta:
        model = Profile
        fields = [
            'user', 'username', 'first_name', 'last_name',
            'file', 'uploaded_at', 'type',
        ]