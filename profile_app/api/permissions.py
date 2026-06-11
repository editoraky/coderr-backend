"""
Permissions für die Profile-Endpoints.

IsOwnerOrReadOnly trennt Lesen von Ändern: jeder eingeloggte
Benutzer darf ein Profil lesen, aber nur der Eigentümer darf es
per PATCH bearbeiten.
"""
from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Lesen für alle Eingeloggten, Ändern nur für den Eigentümer."""

    def has_object_permission(self, request, view, obj):
        """Sichere Methoden frei; schreibende nur, wenn obj dem User gehört."""
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user