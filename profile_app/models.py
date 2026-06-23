"""Profile model for the Coderr backend.

Extends the user with application-specific profile data: name, contact
details, profile picture and description. Each user has exactly one
profile (OneToOne). Deleting the user also deletes the profile (CASCADE).
"""
from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Application profile of a Coderr user.

    All text fields default to '' because the API spec requires missing
    values to be returned as an empty string (not null). `file` is the
    exception: an ImageField may be null because it references a file path.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    first_name = models.CharField(max_length=150, default='')
    last_name = models.CharField(max_length=150, default='')
    file = models.ImageField(
        upload_to='profile_pics/',
        blank=True,
        null=True,
    )
    location = models.CharField(max_length=150, default='')
    tel = models.CharField(max_length=50, default='')
    description = models.TextField(default='')
    working_hours = models.CharField(max_length=50, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Profile'
        verbose_name_plural = 'Profiles'
        ordering = ['-created_at']

    def __str__(self):
        return f'Profile of {self.user.username}'