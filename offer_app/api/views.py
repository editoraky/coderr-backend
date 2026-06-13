from django.db.models import Min
from rest_framework import viewsets
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated

from offer_app.models import Offer, OfferDetail
from offer_app.api.pagination import OfferPagination
from offer_app.api.serializers import (
    OfferDetailSerializer,
    OfferListSerializer,
    OfferRetrieveSerializer,
)
from offer_app.api.filters import OfferFilter


class OfferViewSet(viewsets.ReadOnlyModelViewSet):
    """List offers (public) and retrieve a single offer (auth required)."""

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
        if self.action == "retrieve":
            return OfferRetrieveSerializer
        return OfferListSerializer

    def get_permissions(self):
        if self.action == "list":
            return [AllowAny()]
        return [IsAuthenticated()]


class OfferDetailRetrieveView(RetrieveAPIView):
    """Retrieve a single offer detail (auth required)."""

    queryset = OfferDetail.objects.all()
    serializer_class = OfferDetailSerializer
    permission_classes = [IsAuthenticated]