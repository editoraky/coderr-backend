"""
Profile-Model für das Coderr-Backend.

Erweitert den User um anwendungsspezifische Profildaten: Name,
Kontaktinformationen, Profilbild, Beschreibung. Ein User hat genau
ein Profile (OneToOne-Beziehung). Wird der User gelöscht, wird auch
das Profile mitgelöscht (CASCADE).
"""
from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Anwendungs-Profil eines Coderr-Users.

    Alle Text-Felder haben default='', weil die API-Doku verlangt,
    dass fehlende Werte als leerer String (nicht null) zurückgegeben
    werden. file ist die Ausnahme: ImageField darf null sein, weil
    es einen Datei-Pfad referenziert.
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