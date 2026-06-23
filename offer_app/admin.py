"""Admin registration for Offer and OfferDetail."""
from django.contrib import admin

from offer_app.models import Offer, OfferDetail


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    """List and search configuration for offers."""

    list_display = ('title', 'user', 'created_at', 'updated_at')
    search_fields = ('title', 'description')


@admin.register(OfferDetail)
class OfferDetailAdmin(admin.ModelAdmin):
    """List and filter configuration for offer details."""

    list_display = (
        'title', 'offer', 'offer_type', 'price', 'delivery_time_in_days',
    )
    list_filter = ('offer_type',)