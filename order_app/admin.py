"""Admin registration for the Order model."""
from django.contrib import admin

from order_app.models import Order


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """List and filter configuration for orders."""

    list_display = (
        'title', 'customer_user', 'business_user',
        'status', 'price', 'created_at',
    )
    list_filter = ('status', 'offer_type')