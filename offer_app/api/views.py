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
    """Offer endpoints: public list, retrieve (auth),
    create (business only)."""

    pagination_class = OfferPagination
    filterset_class = OfferFilter
    search_fields = ['title', 'description']
    ordering_fields = ['updated_at', 'min_price']

    def get_queryset(self):
        """Annotate min_price/min_delivery_time and prefetch related rows."""
        return (
            Offer.objects.annotate(
                min_price=Min('details__price'),
                min_delivery_time=Min('details__delivery_time_in_days'),
            )
            .select_related('user__profile')
            .prefetch_related('details')
            .order_by('-updated_at')
        )

    def get_serializer_class(self):
        """Choose the serializer per action."""
        if self.action == 'retrieve':
            return OfferRetrieveSerializer
        if self.action in ['create', 'update', 'partial_update']:
            return OfferCreateUpdateSerializer
        return OfferListSerializer

    def get_permissions(self):
        """Set the permissions per action."""
        if self.action == 'list':
            return [AllowAny()]
        if self.action == 'create':
            return [IsBusinessUser()]
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsOwner()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        """Attach the requesting user as the offer's owner."""
        serializer.save(user=self.request.user)


class OfferDetailRetrieveView(RetrieveAPIView):
    """Retrieve a single offer detail (auth required)."""

    queryset = OfferDetail.objects.all()
    serializer_class = OfferDetailSerializer
    permission_classes = [IsAuthenticated]