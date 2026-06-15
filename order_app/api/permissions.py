"""Custom permissions for the order endpoints."""
from rest_framework.permissions import BasePermission


class IsCustomerUser(BasePermission):
    """Allows access only to authenticated users of type 'customer'."""

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.type == 'customer'
        )


class IsOrderBusinessUser(BasePermission):
    """Erlaubt Zugriff nur dem an dieser Order beteiligten business_user."""

    def has_object_permission(self, request, view, obj):
        return obj.business_user == request.user