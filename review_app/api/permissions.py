from rest_framework.permissions import BasePermission


class IsReviewOwner(BasePermission):
    """Object-level permission allowing only the review's author."""

    def has_object_permission(self, request, view, obj):
        return obj.reviewer == request.user