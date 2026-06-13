from django_filters import rest_framework as filters

from offer_app.models import Offer


class OfferFilter(filters.FilterSet):
    """Query-param filters for the offer list (creator, price, delivery)."""

    creator_id = filters.NumberFilter(field_name="user")
    min_price = filters.NumberFilter(field_name="min_price", lookup_expr="gte")
    max_delivery_time = filters.NumberFilter(
        field_name="min_delivery_time", lookup_expr="lte"
    )

    class Meta:
        model = Offer
        fields = []