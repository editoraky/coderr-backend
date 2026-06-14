from rest_framework import serializers

from order_app.models import Order


class OrderSerializer(serializers.ModelSerializer):
    """Serialisiert eine Order fuer Liste und spaeteres Status-Update (PATCH).

    Alle Felder ausser `status` sind read_only: Snapshot-Werte und die
    beteiligten User stehen beim Anlegen fest; per PATCH darf spaeter nur
    der `status` geaendert werden.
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