from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from review_app.models import Review

User = get_user_model()


class ReviewEndpointTestBase(APITestCase):
    """Shared helpers and base fixtures for all review endpoint tests."""

    def _create_user(self, username, user_type):
        """Create a user of the given type and return (user, token)."""
        user = User.objects.create_user(
            username=username, password="testpass123", type=user_type
        )
        token = Token.objects.create(user=user)
        return user, token

    def _authenticate(self, token):
        """Send the given token as the Authorization header."""
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def setUp(self):
        self.business, self.business_token = self._create_user(
            "biz", "business"
        )
        self.customer, self.customer_token = self._create_user(
            "cust", "customer"
        )
        self.list_url = reverse("review-list")


class ReviewListEndpointTests(ReviewEndpointTestBase):
    """GET /api/reviews/ - list, filtering and ordering."""

    def setUp(self):
        super().setUp()
        self.business2, _ = self._create_user("biz2", "business")
        self.customer2, _ = self._create_user("cust2", "customer")
        self.review1 = Review.objects.create(
            business_user=self.business, reviewer=self.customer,
            rating=5, description="First",
        )
        self.review2 = Review.objects.create(
            business_user=self.business2, reviewer=self.customer,
            rating=3, description="Second",
        )
        self.review3 = Review.objects.create(
            business_user=self.business, reviewer=self.customer2,
            rating=4, description="Third",
        )

    def test_list_requires_authentication(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_returns_all_reviews(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

    def test_list_item_contains_expected_fields(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.list_url)
        expected = {
            "id", "business_user", "reviewer",
            "rating", "description", "created_at", "updated_at",
        }
        self.assertEqual(set(response.data[0].keys()), expected)

    def test_filter_by_business_user_id(self):
        self._authenticate(self.customer_token)
        response = self.client.get(
            self.list_url, {"business_user_id": self.business.id}
        )
        ids = [item["business_user"] for item in response.data]
        self.assertEqual(len(ids), 2)
        self.assertTrue(all(bid == self.business.id for bid in ids))

    def test_filter_by_reviewer_id(self):
        self._authenticate(self.customer_token)
        response = self.client.get(
            self.list_url, {"reviewer_id": self.customer.id}
        )
        ids = [item["reviewer"] for item in response.data]
        self.assertEqual(len(ids), 2)
        self.assertTrue(all(rid == self.customer.id for rid in ids))

    def test_ordering_by_rating_ascending(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.list_url, {"ordering": "rating"})
        ratings = [item["rating"] for item in response.data]
        self.assertEqual(ratings, [3, 4, 5])

    def test_ordering_by_updated_at_ascending(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.list_url, {"ordering": "updated_at"})
        ids = [item["id"] for item in response.data]
        self.assertEqual(
            ids, [self.review1.id, self.review2.id, self.review3.id]
        )


class ReviewCreateEndpointTests(ReviewEndpointTestBase):
    """POST /api/reviews/ - creation, permissions and duplicate handling."""

    def _valid_payload(self):
        """Return a valid review body targeting the business user."""
        return {
            "business_user": self.business.id, "rating": 4,
            "description": "Great work",
        }

    def test_create_requires_authentication(self):
        response = self.client.post(self.list_url, self._valid_payload())
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_forbidden_for_non_customer(self):
        self._authenticate(self.business_token)
        response = self.client.post(self.list_url, self._valid_payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_succeeds_for_customer(self):
        self._authenticate(self.customer_token)
        response = self.client.post(self.list_url, self._valid_payload())
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(response.data["reviewer"], self.customer.id)
        self.assertEqual(response.data["business_user"], self.business.id)

    def test_create_sets_reviewer_from_request_user(self):
        self._authenticate(self.customer_token)
        payload = self._valid_payload()
        payload["reviewer"] = self.business.id
        response = self.client.post(self.list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["reviewer"], self.customer.id)

    def test_create_missing_rating(self):
        self._authenticate(self.customer_token)
        payload = {
            "business_user": self.business.id, "description": "No rating"
        }
        response = self.client.post(self.list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_missing_business_user(self):
        self._authenticate(self.customer_token)
        payload = {"rating": 4, "description": "No target"}
        response = self.client.post(self.list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_rating_too_high(self):
        self._authenticate(self.customer_token)
        payload = self._valid_payload()
        payload["rating"] = 6
        response = self.client.post(self.list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_rating_too_low(self):
        self._authenticate(self.customer_token)
        payload = self._valid_payload()
        payload["rating"] = 0
        response = self.client.post(self.list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_nonexistent_business_user_is_bad_request(self):
        self._authenticate(self.customer_token)
        payload = self._valid_payload()
        payload["business_user"] = 999999
        response = self.client.post(self.list_url, payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_duplicate_returns_403(self):
        Review.objects.create(
            business_user=self.business, reviewer=self.customer,
            rating=5, description="Existing",
        )
        self._authenticate(self.customer_token)
        response = self.client.post(self.list_url, self._valid_payload())
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Review.objects.count(), 1)


class ReviewUpdateEndpointTests(ReviewEndpointTestBase):
    """PATCH /api/reviews/{id}/ - owner-only partial update, PUT disabled."""

    def setUp(self):
        super().setUp()
        self.other_customer, self.other_customer_token = self._create_user(
            "cust2", "customer"
        )
        self.review = Review.objects.create(
            business_user=self.business, reviewer=self.customer,
            rating=4, description="Old text",
        )
        self.detail_url = reverse(
            "review-detail", kwargs={"pk": self.review.id}
        )

    def test_patch_requires_authentication(self):
        response = self.client.patch(self.detail_url, {"rating": 5})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_succeeds_for_owner(self):
        self._authenticate(self.customer_token)
        response = self.client.patch(
            self.detail_url, {"rating": 5, "description": "New text"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 5)
        self.assertEqual(self.review.description, "New text")

    def test_patch_forbidden_for_non_owner(self):
        self._authenticate(self.other_customer_token)
        response = self.client.patch(self.detail_url, {"rating": 1})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.review.refresh_from_db()
        self.assertEqual(self.review.rating, 4)

    def test_patch_invalid_rating(self):
        self._authenticate(self.customer_token)
        response = self.client.patch(self.detail_url, {"rating": 99})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_rejects_foreign_field(self):
        self._authenticate(self.customer_token)
        response = self.client.patch(
            self.detail_url, {"business_user": self.business.id}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_not_found(self):
        self._authenticate(self.customer_token)
        url = reverse("review-detail", kwargs={"pk": 999999})
        response = self.client.patch(url, {"rating": 5})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_put_is_not_allowed(self):
        self._authenticate(self.customer_token)
        response = self.client.put(
            self.detail_url, {"rating": 5, "description": "x"}
        )
        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )


class ReviewDeleteEndpointTests(ReviewEndpointTestBase):
    """DELETE /api/reviews/{id}/ - owner-only deletion."""

    def setUp(self):
        super().setUp()
        self.other_customer, self.other_customer_token = self._create_user(
            "cust2", "customer"
        )
        self.review = Review.objects.create(
            business_user=self.business, reviewer=self.customer,
            rating=4, description="To delete",
        )
        self.detail_url = reverse(
            "review-detail", kwargs={"pk": self.review.id}
        )

    def test_delete_requires_authentication(self):
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_succeeds_for_owner(self):
        self._authenticate(self.customer_token)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Review.objects.filter(pk=self.review.id).exists())

    def test_delete_forbidden_for_non_owner(self):
        self._authenticate(self.other_customer_token)
        response = self.client.delete(self.detail_url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Review.objects.filter(pk=self.review.id).exists())

    def test_delete_not_found(self):
        self._authenticate(self.customer_token)
        url = reverse("review-detail", kwargs={"pk": 999999})
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ReviewModelTests(TestCase):
    """Tests for the Review model in review_app."""

    def test_str_representation(self):
        """str(review) shows reviewer, business user and rating."""
        reviewer = User.objects.create_user(
            username="rev", password="testpass123", type="customer"
        )
        business = User.objects.create_user(
            username="biz_str", password="testpass123", type="business"
        )
        review = Review.objects.create(
            business_user=business, reviewer=reviewer,
            rating=4, description="Solid work",
        )
        expected = (
            f"{reviewer.username} → {business.username} ({review.rating})"
        )
        self.assertEqual(str(review), expected)