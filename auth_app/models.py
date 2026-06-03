"""
Custom User Model für das Coderr-Backend.

Erweitert Djangos AbstractUser um ein `type`-Feld, das zwischen
Customer- und Business-Usern unterscheidet. Alle anderen User-Felder
(username, email, password, first_name, last_name, is_staff,
is_active, is_superuser, date_joined, groups, user_permissions)
kommen aus AbstractUser.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Coderr-spezifischer User mit type-Feld für Rollen-Unterscheidung.

    first_name und last_name sind durch AbstractUser zwar verfügbar,
    werden aber NICHT genutzt. Die maßgeblichen Profilnamen liegen
    laut API-Doku im Profile-Model (Phase 2.3).
    """

    class UserType(models.TextChoices):
        """Aufzählung der erlaubten User-Rollen."""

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