"""Admin registration for the Profile model."""
from django.contrib import admin

from profile_app.models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    """List and search configuration for profiles."""

    list_display = (
        'user', 'first_name', 'last_name', 'location', 'created_at',
    )
    search_fields = ('user__username', 'first_name', 'last_name',)