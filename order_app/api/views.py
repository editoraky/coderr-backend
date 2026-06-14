from django.db.models import Q
from rest_framework.mixins import ListModelMixin
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import GenericViewSet

from order_app.models import Order
from order_app.api.serializers import OrderSerializer


class OrderViewSet(ListModelMixin, GenericViewSet):
    """Order-Endpoints. Aktuell: Liste der Orders des angemeldeten Users."""

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        """Orders, in denen der User Kunde ODER Business ist."""
        user = self.request.user
        return Order.objects.filter(
            Q(customer_user=user) | Q(business_user=user)
        )