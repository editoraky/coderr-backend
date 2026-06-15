from django.db.models import Q
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.mixins import (
    ListModelMixin, CreateModelMixin, UpdateModelMixin, DestroyModelMixin,
)
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.viewsets import GenericViewSet
from rest_framework.response import Response

from order_app.models import Order
from order_app.api.serializers import OrderSerializer, OrderCreateSerializer
from order_app.api.permissions import IsCustomerUser
from .serializers import (
    OrderSerializer, OrderCreateSerializer, OrderStatusUpdateSerializer,
)
from .permissions import IsCustomerUser, IsOrderBusinessUser

User = get_user_model()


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


class BaseBusinessOrderCountView(APIView):
    """Basis für die Count-Endpunkte: zählt Orders eines Business-Users."""

    permission_classes = [IsAuthenticated]
    status_value = None
    response_key = None

    def get(self, request, business_user_id):
        """Zählt die Orders des Business-Users mit status_value."""
        business_user = get_object_or_404(User, pk=business_user_id, type="business")
        count = Order.objects.filter(
            business_user=business_user, status=self.status_value
        ).count()
        return Response({self.response_key: count})


class OrderCountView(BaseBusinessOrderCountView):
    """Anzahl der laufenden (in_progress) Bestellungen eines Business-Users."""

    status_value = "in_progress"
    response_key = "order_count"


class CompletedOrderCountView(BaseBusinessOrderCountView):
    """Anzahl der abgeschlossenen (completed) Bestellungen eines Business-Users."""

    status_value = "completed"
    response_key = "completed_order_count"