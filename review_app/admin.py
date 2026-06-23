"""Admin registration for the Review model."""
from django.contrib import admin

from review_app.models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """List, filter and search configuration for reviews."""

    list_display = ('business_user', 'reviewer', 'rating', 'created_at')
    list_filter = ('rating',)
    search_fields = ('description',)