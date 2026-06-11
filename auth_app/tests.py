"""
Tests für das Custom User Model in auth_app.

Coderr-spezifische Erweiterung: das `type`-Feld unterscheidet
zwischen Customer- und Business-Usern. Diese Tests verifizieren,
dass das Modell beide Rollen korrekt anlegt, ungültige Werte
ablehnt, `type` als Pflichtfeld behandelt und eine sinnvolle
__str__-Repräsentation liefert.
"""
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase
from django.core.exceptions import ValidationError
from django.test import TestCase

from auth_app.models import User
from profile_app.models import Profile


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


class RegistrationEndpointTests(APITestCase):
    """Tests for POST /api/registration/."""

    def setUp(self):
        """Store the registration URL and a valid payload."""
        self.url = reverse('registration')
        self.payload = {
            'username': 'newuser',
            'email': 'new@coderr.de',
            'password': 'securepass123',
            'repeated_password': 'securepass123',
            'type': 'customer',
        }

    def test_registration_succeeds_with_valid_data(self):
        """Valid data returns 201 and the token-and-user payload."""
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['username'], 'newuser')
        self.assertEqual(response.data['email'], 'new@coderr.de')
        self.assertIn('user_id', response.data)

    def test_registration_creates_user_and_token(self):
        """A successful registration persists the user and a token."""
        self.client.post(self.url, self.payload)
        self.assertTrue(User.objects.filter(username='newuser').exists())
        user = User.objects.get(username='newuser')
        self.assertTrue(Token.objects.filter(user=user).exists())

    def test_password_mismatch_returns_400(self):
        """Mismatched passwords are rejected with 400."""
        self.payload['repeated_password'] = 'different'
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_username_returns_400(self):
        """Registering an existing username is rejected with 400."""
        User.objects.create_user(
            username='newuser', password='x', type='customer'
        )
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_email_returns_400(self):
        """A missing email is rejected with 400."""
        del self.payload['email']
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_invalid_type_returns_400(self):
        """An invalid type value is rejected with 400."""
        self.payload['type'] = 'invalid'
        response = self.client.post(self.url, self.payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_not_in_response(self):
        """The response never echoes the password fields."""
        response = self.client.post(self.url, self.payload)
        self.assertNotIn('password', response.data)
        self.assertNotIn('repeated_password', response.data)

    def test_registration_creates_profile_for_user(self):
        """Registrierung legt automatisch ein leeres Profil an."""
        payload = {
            'username': 'fresh_user', 'email': 'fresh@x.de',
            'password': 'pass12345', 'repeated_password': 'pass12345',
            'type': 'customer',
        }
        response = self.client.post(reverse('registration'), payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            Profile.objects.filter(user_id=response.data['user_id']).exists()
        )


class LoginEndpointTests(APITestCase):
    """Tests for POST /api/login/."""

    def setUp(self):
        """Create a user and store the login URL."""
        self.url = reverse('login')
        self.user = User.objects.create_user(
            username='loginuser', password='securepass123', type='customer'
        )

    def test_login_succeeds_with_valid_credentials(self):
        """Valid credentials return 200 and the token-and-user payload."""
        response = self.client.post(
            self.url, {'username': 'loginuser', 'password': 'securepass123'}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['user_id'], self.user.id)

    def test_login_wrong_password_returns_400(self):
        """A wrong password is rejected with 400."""
        response = self.client.post(
            self.url, {'username': 'loginuser', 'password': 'wrong'}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_unknown_user_returns_400(self):
        """An unknown username is rejected with 400."""
        response = self.client.post(
            self.url, {'username': 'ghost', 'password': 'securepass123'}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_missing_password_returns_400(self):
        """A missing password field is rejected with 400."""
        response = self.client.post(self.url, {'username': 'loginuser'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)