"""Custom permissions for the order endpoints."""
from rest_framework.permissions import BasePermission


class IsCustomerUser(BasePermission):
    """Allows access only to authenticated users of type 'customer'."""

    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.type == 'customer'
        )