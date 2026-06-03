"""
Tests für das Custom User Model in auth_app.

Coderr-spezifische Erweiterung: das `type`-Feld unterscheidet
zwischen Customer- und Business-Usern. Diese Tests verifizieren,
dass das Modell beide Rollen korrekt anlegt, ungültige Werte
ablehnt, `type` als Pflichtfeld behandelt und eine sinnvolle
__str__-Repräsentation liefert.
"""
from django.core.exceptions import ValidationError
from django.test import TestCase

from auth_app.models import User


class UserModelTests(TestCase):
    """Verifiziert das Verhalten des Custom User Models."""

    def test_create_customer_user(self):
        """Ein User mit type='customer' lässt sich anlegen und speichern."""
        user = User.objects.create_user(
            username='alice',
            email='[email protected]',
            password='secret123',
            type='customer',
        )
        self.assertEqual(user.username, 'alice')
        self.assertEqual(user.type, 'customer')

    def test_create_business_user(self):
        """Ein User mit type='business' lässt sich anlegen und speichern."""
        user = User.objects.create_user(
            username='bob',
            email='[email protected]',
            password='secret123',
            type='business',
        )
        self.assertEqual(user.type, 'business')

    def test_invalid_type_raises_validation_error(self):
        """Ein ungültiger type-Wert wird beim Validieren abgelehnt."""
        user = User(
            username='eve',
            email='[email protected]',
            type='admin',
        )
        with self.assertRaises(ValidationError):
            user.full_clean()

    def test_type_is_required(self):
        """Wenn type fehlt, schlägt die Validierung fehl."""
        user = User(
            username='dan',
            email='[email protected]',
        )
        with self.assertRaises(ValidationError):
            user.full_clean()

    def test_str_representation(self):
        """__str__ liefert 'username (type)' für Admin- und Debug-Zwecke."""
        user = User.objects.create_user(
            username='charlie',
            email='[email protected]',
            password='secret123',
            type='customer',
        )
        self.assertEqual(str(user), 'charlie (customer)')