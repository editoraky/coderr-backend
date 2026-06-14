from rest_framework.permissions import BasePermission


class IsBusinessUser(BasePermission):
    """Erlaubt Zugriff nur für authentifizierte User vom type 'business'.

    Anonyme Anfragen scheitern bereits an `is_authenticated` (False),
    was DRF als NotAuthenticated (401) auswirft. Authentifizierte
    Nicht-Business-User scheitern an der type-Prüfung und enden als
    PermissionDenied (403).
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.type == 'business'
        )


class IsOwner(BasePermission):
    """Erlaubt Aendern/Loeschen nur dem Eigentuemer des Objekts.

    Object-Level: greift erst, wenn die View das Objekt via get_object()
    geladen hat. Anonyme werden vorher von IsAuthenticated mit 401
    abgefangen; ein authentifizierter Nicht-Eigentuemer endet hier als 403.
    """

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user