"""Permissions for the profile endpoints.

IsOwnerOrReadOnly separates reading from editing: any logged-in user
may read a profile, but only the owner may edit it via PATCH.
"""
from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Read for all logged-in users, edit only for the owner."""

    def has_object_permission(self, request, view, obj):
        """Safe methods allowed; writes only when obj belongs to the user."""
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user