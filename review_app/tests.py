from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from review_app.models import Review

User = get_user_model()


class ReviewModelTests(TestCase):
    """Unit tests for the Review model: fields, relations, constraints."""

    def setUp(self):
        """Create one customer (reviewer) and one business user."""
        self.reviewer = User.objects.create_user(
            username='reviewer1', password='pw12345', type='customer'
        )
        self.business = User.objects.create_user(
            username='business1', password='pw12345', type='business'
        )

    def _make_review(self, **overrides):
        """Create and save a valid review, allowing per-test overrides."""
        data = {
            'business_user': self.business,
            'reviewer': self.reviewer,
            'rating': 4,
            'description': 'Sehr guter Service.',
        }
        data.update(overrides)
        return Review.objects.create(**data)

    def test_review_persists_with_valid_data(self):
        """A review with valid fields is stored in the database."""
        review = self._make_review()
        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(review.business_user, self.business)
        self.assertEqual(review.reviewer, self.reviewer)
        self.assertEqual(review.rating, 4)

    def test_reverse_relations_resolve(self):
        """Both related_name accessors return the created review."""
        review = self._make_review()
        self.assertIn(review, self.reviewer.reviews_written.all())
        self.assertIn(review, self.business.reviews_received.all())

    def test_rating_below_minimum_is_invalid(self):
        """A rating below 1 fails validation on the rating field."""
        review = Review(
            business_user=self.business, reviewer=self.reviewer,
            rating=0, description='x',
        )
        with self.assertRaises(ValidationError) as ctx:
            review.full_clean()
        self.assertIn('rating', ctx.exception.message_dict)

    def test_rating_above_maximum_is_invalid(self):
        """A rating above 5 fails validation on the rating field."""
        review = Review(
            business_user=self.business, reviewer=self.reviewer,
            rating=6, description='x',
        )
        with self.assertRaises(ValidationError) as ctx:
            review.full_clean()
        self.assertIn('rating', ctx.exception.message_dict)

    def test_rating_boundaries_are_valid(self):
        """Ratings of exactly 1 and 5 pass model validation."""
        for value in (1, 5):
            review = Review(
                business_user=self.business, reviewer=self.reviewer,
                rating=value, description='x',
            )
            review.full_clean()

    def test_missing_description_is_invalid(self):
        """A review without a description fails model validation."""
        review = Review(
            business_user=self.business, reviewer=self.reviewer,
            rating=4,
        )
        with self.assertRaises(ValidationError) as ctx:
            review.full_clean()
        self.assertIn('description', ctx.exception.message_dict)

    def test_duplicate_review_raises_integrity_error(self):
        """The same reviewer cannot review the same business twice."""
        self._make_review()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self._make_review()

    def test_timestamps_are_set_on_create(self):
        """created_at and updated_at are populated automatically."""
        review = self._make_review()
        self.assertIsNotNone(review.created_at)
        self.assertIsNotNone(review.updated_at)

    def test_str_returns_readable_label(self):
        """__str__ names reviewer, business user and rating."""
        review = self._make_review()
        expected = (
            f'{self.reviewer.username} → '
            f'{self.business.username} ({review.rating})'
        )
        self.assertEqual(str(review), expected)