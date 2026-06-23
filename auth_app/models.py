"""Custom user model for the Coderr backend.

Extends Django's AbstractUser with a `type` field that distinguishes
customer users from business users. All other user fields (username,
email, password, first_name, last_name, is_staff, is_active,
is_superuser, date_joined, groups, user_permissions) come from
AbstractUser.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Coderr-specific user with a `type` field for role distinction.

    first_name and last_name are inherited from AbstractUser but are NOT
    used here; per the API spec the authoritative profile names live on
    the Profile model.
    """

    class UserType(models.TextChoices):
        """Enumeration of the allowed user roles."""

        CUSTOMER = 'customer', 'Customer'
        BUSINESS = 'business', 'Business'

    type = models.CharField(
        max_length=10,
        choices=UserType.choices,
    )

    REQUIRED_FIELDS = ['email', 'type']

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['username']

    def __str__(self):
        return f'{self.username} ({self.type})'