"""Admin registration for the custom user model."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from auth_app.models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """User admin extended with the Coderr type field."""

    list_display = ('username', 'email', 'type', 'is_staff', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('Coderr', {'fields': ('type',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Coderr', {'fields': ('type',)}),
    )