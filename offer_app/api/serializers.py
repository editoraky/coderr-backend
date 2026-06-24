from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from offer_app.models import Offer, OfferDetail

User = get_user_model()


class UserDetailsSerializer(serializers.ModelSerializer):
    """Compact author info for an offer (used as nested user_details)."""

    first_name = serializers.CharField(source='profile.first_name')
    last_name = serializers.CharField(source='profile.last_name')

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username']


class OfferDetailSerializer(serializers.ModelSerializer):
    """Full representation of a single OfferDetail
    (GET /offerdetails/{id}/)."""

    class Meta:
        model = OfferDetail
        fields = [
            'id', 'title', 'revisions', 'delivery_time_in_days',
            'price', 'features', 'offer_type',
        ]


class OfferDetailLinkSerializer(serializers.ModelSerializer):
    """Link entry {id, url} pointing to an OfferDetail's own endpoint."""

    url = serializers.HyperlinkedIdentityField(view_name='offerdetail-detail')

    class Meta:
        model = OfferDetail
        fields = ['id', 'url']


class OfferRetrieveSerializer(serializers.ModelSerializer):
    """Base offer shape for the detail view (GET /offers/{id}/)."""

    details = OfferDetailLinkSerializer(many=True, read_only=True)
    min_price = serializers.DecimalField(
        max_digits=10, decimal_places=2, read_only=True
    )
    min_delivery_time = serializers.IntegerField(read_only=True)

    class Meta:
        model = Offer
        fields = [
            'id', 'user', 'title', 'image', 'description',
            'created_at', 'updated_at', 'details',
            'min_price', 'min_delivery_time',
        ]


class OfferListSerializer(OfferRetrieveSerializer):
    """List shape (GET /offers/) = detail shape plus user_details."""

    user_details = UserDetailsSerializer(source='user', read_only=True)

    class Meta(OfferRetrieveSerializer.Meta):
        fields = OfferRetrieveSerializer.Meta.fields + ['user_details']


class OfferCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializes creating an offer together with its three details.

    Accepts exactly three nested details in the request and creates them
    together with the offer in a single atomic transaction. The response
    contains the offer with all three details as full objects.
    """

    details = OfferDetailSerializer(many=True)

    class Meta:
        model = Offer
        fields = ['id', 'title', 'image', 'description', 'details']

    def validate_details(self, value):
        """3 details required on create; offer_type per detail on update."""
        if self.instance is None and len(value) != 3:
            raise serializers.ValidationError(
                'An offer must contain exactly 3 details.'
            )
        if self.instance is not None:
            for detail in value:
                if not detail.get('offer_type'):
                    raise serializers.ValidationError(
                        'Each detail must include offer_type to identify it.'
                    )
        return value

    def create(self, validated_data):
        """Create the offer and its three details in a single transaction."""
        details_data = validated_data.pop('details')
        with transaction.atomic():
            offer = Offer.objects.create(**validated_data)
            for detail_data in details_data:
                OfferDetail.objects.create(offer=offer, **detail_data)
        return offer

    def update(self, instance, validated_data):
        """Update offer fields and — if provided — the matching details."""
        details_data = validated_data.pop('details', None)
        self._apply_fields(instance, validated_data)
        instance.save()
        if details_data is not None:
            self._update_details(instance, details_data)
        return instance

    def _apply_fields(self, obj, data):
        """Set the given fields on the object (without saving)."""
        for attr, value in data.items():
            setattr(obj, attr, value)

    def _update_details(self, offer, details_data):
        """Update each existing detail in place by matching offer_type."""
        for detail_data in details_data:
            detail = offer.details.get(offer_type=detail_data['offer_type'])
            self._apply_fields(detail, detail_data)
            detail.save()