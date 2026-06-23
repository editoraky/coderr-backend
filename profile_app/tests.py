"""
Tests for the Profile model in profile_app.

Verifies: the OneToOne relation to the user, string field defaults
of empty string (per the docs), optional file uploads, the
automatic created_at timestamp, CASCADE behavior when the user is
deleted and a meaningful __str__ representation.
"""
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from auth_app.models import User
from profile_app.models import Profile

SMALL_GIF = (
    b'\x47\x49\x46\x38\x39\x61\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00'
    b'\xff\xff\xff\x21\xf9\x04\x01\x00\x00\x00\x00\x2c\x00\x00\x00\x00'
    b'\x01\x00\x01\x00\x00\x02\x02\x44\x01\x00\x3b'
)

class ProfileModelTests(TestCase):
    """Verifies the behavior of the Profile model."""

    def setUp(self):
        """Creates a default user for each test."""
        self.user = User.objects.create_user(
            username='maxine',
            email='[email protected]',
            password='secret123',
            type='business',
        )

    def test_create_profile_with_user(self):
        """A profile can be created for a user."""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(profile.user, self.user)

    def test_string_fields_default_empty(self):
        """All text fields default to empty string, not None."""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(profile.first_name, '')
        self.assertEqual(profile.last_name, '')
        self.assertEqual(profile.location, '')
        self.assertEqual(profile.tel, '')
        self.assertEqual(profile.description, '')
        self.assertEqual(profile.working_hours, '')

    def test_file_is_optional(self):
        """A profile can be created without a file upload."""
        profile = Profile.objects.create(user=self.user)
        self.assertFalse(profile.file)

    def test_created_at_is_set_automatically(self):
        """created_at is filled in automatically on creation."""
        profile = Profile.objects.create(user=self.user)
        self.assertIsNotNone(profile.created_at)

    def test_one_profile_per_user(self):
        """A user can have at most one profile (OneToOne constraint)."""
        Profile.objects.create(user=self.user)
        with self.assertRaises(IntegrityError):
            Profile.objects.create(user=self.user)

    def test_cascade_delete_when_user_deleted(self):
        """Deleting the user also deletes the profile."""
        profile = Profile.objects.create(user=self.user)
        profile_id = profile.id
        self.user.delete()
        self.assertFalse(Profile.objects.filter(id=profile_id).exists())

    def test_str_representation(self):
        """__str__ returns 'Profile of <username>' for admin/debug."""
        profile = Profile.objects.create(user=self.user)
        self.assertEqual(str(profile), 'Profile of maxine')


class ProfileDetailEndpointTests(APITestCase):
    """GET and PATCH on /api/profile/{pk}/."""

    def setUp(self):
        """Creates the owner, another user, their profiles and tokens."""
        self.owner = User.objects.create_user(
            username='owner_biz', email='owner@biz.de',
            password='pass12345', type='business',
        )
        self.profile = Profile.objects.create(
            user=self.owner, first_name='Max', last_name='Mustermann',
            location='Berlin', tel='123456789',
            description='Business description', working_hours='9-17',
        )
        self.other = User.objects.create_user(
            username='other_cust', email='other@cust.de',
            password='pass12345', type='customer',
        )
        Profile.objects.create(user=self.other)
        self.owner_token = Token.objects.create(user=self.owner)
        self.other_token = Token.objects.create(user=self.other)
        self.url = reverse('profile-detail', kwargs={'pk': self.owner.id})

    def authenticate(self, token):
        """Attaches the token as the Authorization header."""
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)

    def test_get_profile_authenticated_returns_200(self):
        """Authenticated users may retrieve a profile."""
        self.authenticate(self.owner_token)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_profile_has_exactly_documented_fields(self):
        """The detail response contains exactly the 12 documented fields."""
        self.authenticate(self.owner_token)
        response = self.client.get(self.url)
        expected = {
            'user', 'username', 'first_name', 'last_name', 'file',
            'location', 'tel', 'description', 'working_hours',
            'type', 'email', 'created_at',
        }
        self.assertEqual(set(response.data.keys()), expected)

    def test_get_profile_empty_text_fields_are_empty_string(self):
        """Missing text fields come back as '', not as null."""
        self.authenticate(self.other_token)
        url = reverse('profile-detail', kwargs={'pk': self.other.id})
        response = self.client.get(url)
        self.assertEqual(response.data['first_name'], '')
        self.assertEqual(response.data['location'], '')
        self.assertEqual(response.data['working_hours'], '')

    def test_get_profile_unauthenticated_returns_401(self):
        """Without a token the response is 401 (not 403)."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_profile_not_found_returns_404(self):
        """An unknown pk returns 404."""
        self.authenticate(self.owner_token)
        url = reverse('profile-detail', kwargs={'pk': 9999})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_profile_owner_updates_field_returns_200(self):
        """The owner may update their profile."""
        self.authenticate(self.owner_token)
        response = self.client.patch(
            self.url, {'location': 'Hamburg'}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['location'], 'Hamburg')

    def test_patch_profile_owner_can_upload_file(self):
        """An image can be uploaded via PATCH in the body."""
        self.authenticate(self.owner_token)
        upload = SimpleUploadedFile(
            'a.gif', SMALL_GIF, content_type='image/gif'
        )
        response = self.client.patch(
            self.url, {'file': upload}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.profile.refresh_from_db()
        self.assertTrue(self.profile.file)

    def test_patch_without_file_keeps_existing_image(self):
        """When no file is sent the existing image is kept."""
        self.profile.file.save(
            'keep.gif', SimpleUploadedFile('keep.gif', SMALL_GIF), save=True
        )
        self.authenticate(self.owner_token)
        self.client.patch(self.url, {'location': 'Köln'}, format='multipart')
        self.profile.refresh_from_db()
        self.assertTrue(self.profile.file)

    def test_patch_profile_non_owner_returns_403(self):
        """An authenticated non-owner may not update (403)."""
        self.authenticate(self.other_token)
        response = self.client.patch(
            self.url, {'location': 'Hamburg'}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_profile_unauthenticated_returns_401(self):
        """Without a token PATCH returns 401."""
        response = self.client.patch(
            self.url, {'location': 'Hamburg'}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_profile_not_found_returns_404(self):
        """PATCH on an unknown pk returns 404."""
        self.authenticate(self.owner_token)
        url = reverse('profile-detail', kwargs={'pk': 9999})
        response = self.client.patch(
            url, {'location': 'Hamburg'}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_profile_owner_updates_email_returns_200(self):
        """Patching email writes the new address onto the user."""
        self.authenticate(self.owner_token)
        response = self.client.patch(
            self.url, {'email': 'new@biz.de'}, format='multipart'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.email, 'new@biz.de')


class BusinessProfileListEndpointTests(APITestCase):
    """GET on /api/profiles/business/."""

    def setUp(self):
        """Creates one business and one customer user with a profile."""
        self.biz = User.objects.create_user(
            username='biz1', email='b1@x.de',
            password='pass12345', type='business',
        )
        Profile.objects.create(
            user=self.biz, first_name='Max', location='Berlin',
            tel='123', working_hours='9-17',
        )
        self.cust = User.objects.create_user(
            username='cust1', email='c1@x.de',
            password='pass12345', type='customer',
        )
        Profile.objects.create(user=self.cust)
        self.token = Token.objects.create(user=self.biz)
        self.url = reverse('profiles-business')

    def authenticate(self):
        """Authenticates the client as the business user."""
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def test_authenticated_returns_200(self):
        """Authenticated users receive the business list."""
        self.authenticate()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_only_business_users_listed(self):
        """Customers do not appear in the business list."""
        self.authenticate()
        response = self.client.get(self.url)
        usernames = [item['username'] for item in response.data]
        self.assertIn('biz1', usernames)
        self.assertNotIn('cust1', usernames)

    def test_business_item_has_exactly_documented_fields(self):
        """A list item has exactly the documented fields,
        without email/created_at."""
        self.authenticate()
        response = self.client.get(self.url)
        item = response.data[0]
        expected = {
            'user', 'username', 'first_name', 'last_name', 'file',
            'location', 'tel', 'description', 'working_hours', 'type',
        }
        self.assertEqual(set(item.keys()), expected)

    def test_response_is_plain_list_not_paginated(self):
        """The response is a plain array, not a pagination object."""
        self.authenticate()
        response = self.client.get(self.url)
        self.assertIsInstance(response.data, list)

    def test_unauthenticated_returns_401(self):
        """Without a token the response is 401."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class CustomerProfileListEndpointTests(APITestCase):
    """GET on /api/profiles/customer/."""

    def setUp(self):
        """Creates one customer and one business user with a profile."""
        self.cust = User.objects.create_user(
            username='cust2', email='c2@x.de',
            password='pass12345', type='customer',
        )
        Profile.objects.create(
            user=self.cust, first_name='Jane', last_name='Doe'
        )
        self.biz = User.objects.create_user(
            username='biz2', email='b2@x.de',
            password='pass12345', type='business',
        )
        Profile.objects.create(user=self.biz)
        self.token = Token.objects.create(user=self.cust)
        self.url = reverse('profiles-customer')

    def authenticate(self):
        """Authenticates the client as the customer user."""
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + self.token.key)

    def test_authenticated_returns_200(self):
        """Authenticated users receive the customer list."""
        self.authenticate()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_only_customers_listed(self):
        """Business users do not appear in the customer list."""
        self.authenticate()
        response = self.client.get(self.url)
        usernames = [item['username'] for item in response.data]
        self.assertIn('cust2', usernames)
        self.assertNotIn('biz2', usernames)

    def test_customer_item_has_exactly_documented_fields(self):
        """An item has user/username/name/file/uploaded_at/type
        and nothing else."""
        self.authenticate()
        response = self.client.get(self.url)
        item = response.data[0]
        expected = {
            'user', 'username', 'first_name', 'last_name',
            'file', 'uploaded_at', 'type',
        }
        self.assertEqual(set(item.keys()), expected)

    def test_uploaded_at_is_present(self):
        """The customer list uses uploaded_at (not created_at)."""
        self.authenticate()
        response = self.client.get(self.url)
        self.assertIn('uploaded_at', response.data[0])

    def test_response_is_plain_list_not_paginated(self):
        """The response is a plain array, not a pagination object."""
        self.authenticate()
        response = self.client.get(self.url)
        self.assertIsInstance(response.data, list)

    def test_unauthenticated_returns_401(self):
        """Without a token the response is 401."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)