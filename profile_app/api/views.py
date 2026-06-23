"""Views for the profile endpoints.

ProfileDetailView: GET + PATCH of a single profile, addressed via the
user id. The two list views return all business resp. customer profiles
as a plain list (without pagination).
"""
from django.shortcuts import get_object_or_404

from rest_framework.generics import ListAPIView, RetrieveUpdateAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated

from profile_app.api.permissions import IsOwnerOrReadOnly
from profile_app.api.serializers import (
    BusinessProfileSerializer,
    CustomerProfileSerializer,
    ProfileDetailSerializer,
)
from profile_app.models import Profile


class ProfileDetailView(RetrieveUpdateAPIView):
    """GET and PATCH of a profile, addressed via the user id."""

    queryset = Profile.objects.all()
    serializer_class = ProfileDetailSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_object(self):
        """Fetch the profile by the user id from the URL and check access."""
        profile = get_object_or_404(Profile, user_id=self.kwargs['pk'])
        self.check_object_permissions(self.request, profile)
        return profile


class BusinessProfileListView(ListAPIView):
    """List of all business-user profiles (without pagination)."""

    queryset = Profile.objects.filter(user__type='business')
    serializer_class = BusinessProfileSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class CustomerProfileListView(ListAPIView):
    """List of all customer profiles (without pagination)."""

    queryset = Profile.objects.filter(user__type='customer')
    serializer_class = CustomerProfileSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None