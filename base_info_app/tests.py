"""Tests for the platform statistics endpoint (GET /api/base-info/).

Covers public access (AllowAny), the exact response shape, the four
aggregated counts against a known database state, the rounding of
average_rating to one decimal, the empty-database defaults, and the
fact that only GET is exposed.
"""
from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from offer_app.models import Offer
from profile_app.models import Profile
from review_app.models import Review

User = get_user_model()


def create_user_with_profile(username, user_type):
    """Create a user of the given type plus their one-to-one Profile."""
    user = User.objects.create_user(
        username=username,
        password='testpass123',
        email=f'{username}@coderr.de',
        type=user_type,
    )
    Profile.objects.create(user=user)
    return user


def create_review(business, reviewer, rating):
    """Create a single review from reviewer for the business user."""
    return Review.objects.create(
        business_user=business,
        reviewer=reviewer,
        rating=rating,
        description='review text',
    )


def create_offer(business, title):
    """Create a single offer owned by the business user."""
    return Offer.objects.create(
        user=business, title=title, description='desc',
    )


class BaseInfoEndpointTests(APITestCase):
    """Behaviour of the GET /api/base-info/ statistics endpoint."""

    def setUp(self):
        self.url = reverse('base-info')

    def test_get_returns_200_without_authentication(self):
        """An anonymous client may read the statistics (AllowAny)."""
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_response_contains_exactly_the_four_keys(self):
        """The payload holds exactly the four documented keys."""
        response = self.client.get(self.url)
        expected_keys = {
            'review_count',
            'average_rating',
            'business_profile_count',
            'offer_count',
        }
        self.assertEqual(set(response.data.keys()), expected_keys)

    def test_counts_reflect_database_state(self):
        """Each count mirrors the objects present in the database."""
        business = create_user_with_profile('biz_one', 'business')
        customer = create_user_with_profile('cust_one', 'customer')
        create_offer(business, 'Logo')
        create_offer(business, 'Website')
        create_review(business, customer, 5)

        response = self.client.get(self.url)

        self.assertEqual(response.data['review_count'], 1)
        self.assertEqual(response.data['offer_count'], 2)
        self.assertEqual(response.data['business_profile_count'], 1)

    def test_business_profile_count_excludes_customers(self):
        """Only business profiles are counted, not customer profiles."""
        create_user_with_profile('biz_a', 'business')
        create_user_with_profile('biz_b', 'business')
        create_user_with_profile('cust_a', 'customer')

        response = self.client.get(self.url)

        self.assertEqual(response.data['business_profile_count'], 2)

    def test_business_user_without_profile_is_not_counted(self):
        """A business user lacking a Profile is excluded from the count."""
        User.objects.create_user(
            username='biz_no_profile',
            password='testpass123',
            type='business',
        )

        response = self.client.get(self.url)

        self.assertEqual(response.data['business_profile_count'], 0)

    def test_average_rating_is_rounded_to_one_decimal(self):
        """The average of ratings 5, 4, 4 is reported as 4.3."""
        business = create_user_with_profile('biz_rate', 'business')
        for index, rating in enumerate((5, 4, 4)):
            reviewer = create_user_with_profile(f'rater_{index}', 'customer')
            create_review(business, reviewer, rating)

        response = self.client.get(self.url)

        self.assertEqual(response.data['average_rating'], 4.3)

    def test_empty_database_returns_zeroed_stats(self):
        """With no data the counts are 0 and average_rating is 0.0."""
        response = self.client.get(self.url)

        self.assertEqual(response.data['review_count'], 0)
        self.assertEqual(response.data['average_rating'], 0.0)
        self.assertEqual(response.data['business_profile_count'], 0)
        self.assertEqual(response.data['offer_count'], 0)

    def test_post_is_not_allowed(self):
        """The endpoint exposes only GET; POST yields 405."""
        response = self.client.post(self.url, {})
        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )