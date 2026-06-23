from rest_framework.permissions import BasePermission


class IsBusinessUser(BasePermission):
    """Allows access only to authenticated users of type 'business'.

    Anonymous requests already fail on `is_authenticated` (False), which
    DRF raises as NotAuthenticated (401). Authenticated non-business users
    fail the type check and end up as PermissionDenied (403).
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.type == 'business'
        )


class IsOwner(BasePermission):
    """Allows editing/deleting only to the object's owner.

    Object-level: only fires once the view has loaded the object via
    get_object(). Anonymous users are caught earlier by IsAuthenticated
    with 401; an authenticated non-owner ends up here as 403.
    """

    def has_object_permission(self, request, view, obj):
        return obj.user == request.user