from django.db.models import Q
from rest_framework.mixins import (
    ListModelMixin, CreateModelMixin, UpdateModelMixin, DestroyModelMixin,
)
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.viewsets import GenericViewSet

from order_app.models import Order
from order_app.api.serializers import OrderSerializer, OrderCreateSerializer
from order_app.api.permissions import IsCustomerUser
from .serializers import (
    OrderSerializer, OrderCreateSerializer, OrderStatusUpdateSerializer,
)
from .permissions import IsCustomerUser, IsOrderBusinessUser


class OrderViewSet(ListModelMixin, CreateModelMixin, UpdateModelMixin,
                   DestroyModelMixin,
                   GenericViewSet):
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    pagination_class = None

    def get_queryset(self):
        """Eigene Orders für die Liste, sonst alle (für Detail-Aktionen)."""
        if self.action == "list":
            user = self.request.user
            return Order.objects.filter(
                Q(customer_user=user) | Q(business_user=user)
            )
        return Order.objects.all()

    def get_serializer_class(self):
        """Wählt den Serializer je Aktion."""
        if self.action == "create":
            return OrderCreateSerializer
        if self.action == "partial_update":
            return OrderStatusUpdateSerializer
        return OrderSerializer

    def get_permissions(self):
        """Setzt die Permissions je Aktion."""
        if self.action == "create":
            return [IsCustomerUser()]
        if self.action == "partial_update":
            return [IsAuthenticated(), IsOrderBusinessUser()]
        if self.action == "destroy":
            return [IsAdminUser()]
        return [IsAuthenticated()]