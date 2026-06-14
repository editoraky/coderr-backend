from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from offer_app.models import Offer, OfferDetail

User = get_user_model()


class UserDetailsSerializer(serializers.ModelSerializer):
    """Compact author info for an offer (used as nested user_details)."""

    first_name = serializers.CharField(source="profile.first_name")
    last_name = serializers.CharField(source="profile.last_name")

    class Meta:
        model = User
        fields = ["first_name", "last_name", "username"]


class OfferDetailSerializer(serializers.ModelSerializer):
    """Full representation of a single OfferDetail (GET /offerdetails/{id}/)."""

    class Meta:
        model = OfferDetail
        fields = [
            "id", "title", "revisions", "delivery_time_in_days",
            "price", "features", "offer_type",
        ]


class OfferDetailLinkSerializer(serializers.ModelSerializer):
    """Link entry {id, url} pointing to an OfferDetail's own endpoint."""

    url = serializers.HyperlinkedIdentityField(view_name="offerdetail-detail")

    class Meta:
        model = OfferDetail
        fields = ["id", "url"]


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
            "id", "user", "title", "image", "description",
            "created_at", "updated_at", "details",
            "min_price", "min_delivery_time",
        ]


class OfferListSerializer(OfferRetrieveSerializer):
    """List shape (GET /offers/) = detail shape plus user_details."""

    user_details = UserDetailsSerializer(source="user", read_only=True)

    class Meta(OfferRetrieveSerializer.Meta):
        fields = OfferRetrieveSerializer.Meta.fields + ["user_details"]


class OfferCreateUpdateSerializer(serializers.ModelSerializer):
    """Serialisiert das Anlegen eines Offers samt seiner drei Details.

    Nimmt im Request genau drei verschachtelte Details entgegen und legt
    sie zusammen mit dem Offer in einer Transaktion an (atomar). Die
    Antwort enthält das Offer mit allen drei Details als vollen Objekten.
    """

    details = OfferDetailSerializer(many=True)

    class Meta:
        model = Offer
        fields = ['id', 'title', 'image', 'description', 'details']

    def validate_details(self, value):
        """Erzwingt beim Anlegen genau drei Details (Doku: 'muss 3 enthalten')."""
        if len(value) != 3:
            raise serializers.ValidationError('Ein Offer muss genau 3 Details enthalten.')
        return value

    def create(self, validated_data):
        """Legt Offer und seine drei Details in einer Transaktion an."""
        details_data = validated_data.pop('details')
        with transaction.atomic():
            offer = Offer.objects.create(**validated_data)
            for detail_data in details_data:
                OfferDetail.objects.create(offer=offer, **detail_data)
        return offer