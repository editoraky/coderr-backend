"""
Tests für das Profile-Model in profile_app.

Verifiziert: OneToOne-Beziehung zum User, String-Felder-Defaults
auf leeren String (Doku-Vorgabe), optionale Datei-Uploads,
automatisches created_at-Timestamp, CASCADE-Verhalten beim
Löschen des Users und sinnvolle __str__-Repräsentation.
"""
from django.db import IntegrityError
from django.test import TestCase

from auth_app.models import User
from profile_app.models import Profile


class ProfileModelTests(TestCase):
    """Verifiziert das Verhalten des Profile-Models."""

    def setUp(self):
        """Legt einen Standard-User für jeden Test an."""
        self.user = User.objects.create_user(
            username='maxine',
            email='[email protected]',
            password='secret123',
            type='business',
        )

    def test_create_profile_with_user(self):
        """Ein Profile lässt sich für einen User anlegen."""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(profile.user, self.user)

    def test_string_fields_default_empty(self):
        """Alle Text-Felder sind per Default leerer String, nicht None."""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(profile.first_name, '')
        self.assertEqual(profile.last_name, '')
        self.assertEqual(profile.location, '')
        self.assertEqual(profile.tel, '')
        self.assertEqual(profile.description, '')
        self.assertEqual(profile.working_hours, '')

    def test_file_is_optional(self):
        """Profile lässt sich ohne Datei-Upload anlegen."""
        profile = Profile.objects.create(user=self.user)
        self.assertFalse(profile.file)

    def test_created_at_is_set_automatically(self):
        """created_at wird beim Anlegen automatisch befüllt."""
        profile = Profile.objects.create(user=self.user)
        self.assertIsNotNone(profile.created_at)

    def test_one_profile_per_user(self):
        """Ein User kann maximal ein Profile haben (OneToOne-Constraint)."""
        Profile.objects.create(user=self.user)
        with self.assertRaises(IntegrityError):
            Profile.objects.create(user=self.user)

    def test_cascade_delete_when_user_deleted(self):
        """Wenn der User gelöscht wird, wird auch das Profile gelöscht."""
        profile = Profile.objects.create(user=self.user)
        profile_id = profile.id
        self.user.delete()
        self.assertFalse(Profile.objects.filter(id=profile_id).exists())

    def test_str_representation(self):
        """__str__ liefert 'Profile of <username>' für Admin/Debug."""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(str(profile), 'Profile of maxine')