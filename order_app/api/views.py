from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.mixins import (
    CreateModelMixin, DestroyModelMixin, ListModelMixin, UpdateModelMixin,
)
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet

from order_app.models import Order
from order_app.api.permissions import IsCustomerUser, IsOrderBusinessUser
from order_app.api.serializers import (
    OrderCreateSerializer, OrderSerializer, OrderStatusUpdateSerializer,
)

User = get_user_model()


class OrderViewSet(ListModelMixin, CreateModelMixin, UpdateModelMixin,
                   DestroyModelMixin,
                   GenericViewSet):
    """Order endpoints: list own orders, create (customer),
    status PATCH, admin delete."""

    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    pagination_class = None

    def get_queryset(self):
        """Own orders for the list, otherwise all (for detail actions)."""
        if self.action == "list":
            user = self.request.user
            return Order.objects.filter(
                Q(customer_user=user) | Q(business_user=user)
            )
        return Order.objects.all()

    def get_serializer_class(self):
        """Choose the serializer per action."""
        if self.action == "create":
            return OrderCreateSerializer
        if self.action == "partial_update":
            return OrderStatusUpdateSerializer
        return OrderSerializer

    def get_permissions(self):
        """Set the permissions per action."""
        if self.action == "create":
            return [IsCustomerUser()]
        if self.action == "partial_update":
            return [IsAuthenticated(), IsOrderBusinessUser()]
        if self.action == "destroy":
            return [IsAdminUser()]
        return [IsAuthenticated()]


class BaseBusinessOrderCountView(APIView):
    """Base for the count endpoints: counts a business user's
    orders by status."""

    permission_classes = [IsAuthenticated]
    status_value = None
    response_key = None

    def get(self, request, business_user_id):
        """Count the business user's orders with status_value."""
        business_user = get_object_or_404(
            User, pk=business_user_id, type="business"
        )
        count = Order.objects.filter(
            business_user=business_user, status=self.status_value
        ).count()
        return Response({self.response_key: count})


class OrderCountView(BaseBusinessOrderCountView):
    """Number of in-progress orders of a business user."""

    status_value = "in_progress"
    response_key = "order_count"


class CompletedOrderCountView(BaseBusinessOrderCountView):
    """Number of completed orders of a business user."""

    status_value = "completed"
    response_key = "completed_order_count"