from django.db.models import Min
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.viewsets import ModelViewSet

from offer_app.models import Offer, OfferDetail
from offer_app.api.pagination import OfferPagination
from offer_app.api.serializers import (
    OfferDetailSerializer,
    OfferListSerializer,
    OfferRetrieveSerializer,
    OfferCreateUpdateSerializer,
)
from offer_app.api.filters import OfferFilter
from offer_app.api.permissions import IsBusinessUser, IsOwner


class OfferViewSet(ModelViewSet):
    """Offer-Endpoints: öffentliche Liste, Retrieve (auth), Create (nur business)."""

    pagination_class = OfferPagination
    filterset_class = OfferFilter
    search_fields = ["title", "description"]
    ordering_fields = ["updated_at", "min_price"]

    def get_queryset(self):
        return (
            Offer.objects.annotate(
                min_price=Min("details__price"),
                min_delivery_time=Min("details__delivery_time_in_days"),
            )
            .select_related("user__profile")
            .prefetch_related("details")
            .order_by("-updated_at")
        )

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return OfferRetrieveSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return OfferCreateUpdateSerializer
        return OfferListSerializer

    def get_permissions(self):
        if self.action == 'list':
            return [AllowAny()]
        if self.action == 'create':
            return [IsBusinessUser()]
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsOwner()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class OfferDetailRetrieveView(RetrieveAPIView):
    """Retrieve a single offer detail (auth required)."""

    queryset = OfferDetail.objects.all()
    serializer_class = OfferDetailSerializer
    permission_classes = [IsAuthenticated]