from django.db.models import Q
from rest_framework.mixins import ListModelMixin, CreateModelMixin
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import GenericViewSet

from order_app.models import Order
from order_app.api.serializers import OrderSerializer, OrderCreateSerializer
from order_app.api.permissions import IsCustomerUser


class OrderViewSet(ListModelMixin, CreateModelMixin, GenericViewSet):
    pagination_class = None

    def get_queryset(self):
        user = self.request.user
        return Order.objects.filter(
            Q(customer_user=user) | Q(business_user=user)
        )

    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        return OrderSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsCustomerUser()]
        return [IsAuthenticated()]