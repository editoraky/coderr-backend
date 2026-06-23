from rest_framework import serializers
from rest_framework.exceptions import NotFound
from offer_app.models import OfferDetail
from order_app.models import Order


class OrderSerializer(serializers.ModelSerializer):
    """Serializes an order for the list and later status update (PATCH).

    All fields except `status` are read-only: the snapshot values and the
    participating users are fixed at creation time; only `status` may be
    changed later via PATCH.
    """

    class Meta:
        model = Order
        fields = [
            'id', 'customer_user', 'business_user', 'title', 'revisions',
            'delivery_time_in_days', 'price', 'features', 'offer_type',
            'status', 'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'customer_user', 'business_user', 'title', 'revisions',
            'delivery_time_in_days', 'price', 'features', 'offer_type',
            'created_at', 'updated_at',
        ]


class OrderCreateSerializer(OrderSerializer):
    """Creates an order by snapshotting an OfferDetail into a new Order."""

    offer_detail_id = serializers.IntegerField(write_only=True)

    class Meta(OrderSerializer.Meta):
        fields = [*OrderSerializer.Meta.fields, 'offer_detail_id']

    def create(self, validated_data):
        """Snapshot the chosen OfferDetail into a new Order."""
        offer_detail = self._get_offer_detail(
            validated_data['offer_detail_id']
        )
        request = self.context['request']
        return Order.objects.create(
            customer_user=request.user,
            business_user=offer_detail.offer.user,
            title=offer_detail.title,
            revisions=offer_detail.revisions,
            delivery_time_in_days=offer_detail.delivery_time_in_days,
            price=offer_detail.price,
            features=offer_detail.features,
            offer_type=offer_detail.offer_type,
            status='in_progress',
        )

    def _get_offer_detail(self, offer_detail_id):
        """Return the OfferDetail for the id, or raise 404 if it is absent."""
        try:
            return OfferDetail.objects.get(pk=offer_detail_id)
        except OfferDetail.DoesNotExist:
            raise NotFound('The specified offer detail was not found.')


class OrderStatusUpdateSerializer(OrderSerializer):
    """Allows updating the status field only."""

    def validate(self, attrs):
        """Reject every field except status (-> 400)."""
        extra_fields = set(self.initial_data) - {"status"}
        if extra_fields:
            raise serializers.ValidationError(
                "Only the 'status' field may be updated."
            )
        return attrs