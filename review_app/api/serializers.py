from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from review_app.models import Review


class ReviewSerializer(serializers.ModelSerializer):
    """Read representation of a review with all stored fields."""

    class Meta:
        model = Review
        fields = [
            "id", "business_user", "reviewer",
            "rating", "description", "created_at", "updated_at",
        ]
        read_only_fields = fields


class ReviewCreateSerializer(serializers.ModelSerializer):
    """Validates and creates a review; reviewer is set server-side."""

    class Meta:
        model = Review
        fields = [
            "id", "business_user", "reviewer",
            "rating", "description", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "reviewer", "created_at", "updated_at"]

    def validate(self, attrs):
        reviewer = self.context["request"].user
        business_user = attrs["business_user"]
        already_exists = Review.objects.filter(
            reviewer=reviewer, business_user=business_user
        ).exists()
        if already_exists:
            raise PermissionDenied(
                "You have already reviewed this business user."
            )
        return attrs


class ReviewUpdateSerializer(serializers.ModelSerializer):
    """Allows editing only rating and description; rejects other fields."""

    class Meta:
        model = Review
        fields = [
            "id", "business_user", "reviewer",
            "rating", "description", "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "business_user", "reviewer", "created_at", "updated_at",
        ]

    def validate(self, attrs):
        allowed = {"rating", "description"}
        extra = set(self.initial_data) - allowed
        if extra:
            raise serializers.ValidationError(
                {field: "This field cannot be updated." for field in extra}
            )
        return attrs