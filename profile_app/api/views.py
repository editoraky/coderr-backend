"""
Views für die Profile-Endpoints.

ProfileDetailView: GET + PATCH eines einzelnen Profils, adressiert
über die User-ID. Die beiden Listen-Views liefern alle Business-
bzw. Customer-Profile als blanke Liste (ohne Pagination).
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
    """GET und PATCH eines Profils, adressiert über die User-ID."""

    queryset = Profile.objects.all()
    serializer_class = ProfileDetailSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_object(self):
        """Holt das Profil über die User-ID aus der URL und prüft den Zugriff."""
        profile = get_object_or_404(Profile, user_id=self.kwargs['pk'])
        self.check_object_permissions(self.request, profile)
        return profile


class BusinessProfileListView(ListAPIView):
    """Liste aller Geschäftsnutzer-Profile (ohne Pagination)."""

    queryset = Profile.objects.filter(user__type='business')
    serializer_class = BusinessProfileSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class CustomerProfileListView(ListAPIView):
    """Liste aller Kunden-Profile (ohne Pagination)."""

    queryset = Profile.objects.filter(user__type='customer')
    serializer_class = CustomerProfileSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None