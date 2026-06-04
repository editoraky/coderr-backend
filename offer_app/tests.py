"""Tests for the Offer and OfferDetail models.

Covers field defaults, the 1:n relationship, the composite unique
constraint on (offer, offer_type), JSON and Decimal storage, choices
validation, and cascade deletion.
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from offer_app.models import Offer, OfferDetail


def create_business_user():
    """Create and return a single business user for test fixtures."""
    return get_user_model().objects.create_user(
        username='biz',
        password='testpass123',
        email='biz@coderr.de',
        type='business',
    )


def create_offer(user, **overrides):
    """Create an Offer for the given user, allowing field overrides."""
    defaults = {
        'title': 'Website Design',
        'description': 'Professionelles Website-Design.',
    }
    defaults.update(overrides)
    return Offer.objects.create(user=user, **defaults)


def create_detail(offer, offer_type='basic', **overrides):
    """Create an OfferDetail for the given offer, allowing field overrides."""
    defaults = {
        'title': 'Basic Design',
        'revisions': 2,
        'delivery_time_in_days': 5,
        'price': Decimal('100.00'),
        'features': ['Logo Design', 'Visitenkarte'],
        'offer_type': offer_type,
    }
    defaults.update(overrides)
    return OfferDetail.objects.create(offer=offer, **defaults)


class OfferModelTest(TestCase):
    """Behaviour of the Offer model in isolation."""

    def setUp(self):
        self.user = create_business_user()

    def test_create_offer_with_required_fields(self):
        """An offer stores title and its owning user."""
        offer = create_offer(self.user)
        self.assertEqual(offer.title, 'Website Design')
        self.assertEqual(offer.user, self.user)

    def test_offer_image_is_optional(self):
        """An offer can be created without an image."""
        offer = create_offer(self.user)
        self.assertFalse(offer.image)

    def test_offer_is_reachable_from_user(self):
        """The reverse relation user.offers returns the user's offers."""
        offer = create_offer(self.user)
        self.assertIn(offer, self.user.offers.all())

    def test_offer_str_returns_title(self):
        """The string representation of an offer is its title."""
        offer = create_offer(self.user)
        self.assertEqual(str(offer), 'Website Design')

    def test_updated_at_changes_on_save(self):
        """updated_at advances on every save (auto_now)."""
        offer = create_offer(self.user)
        first = offer.updated_at
        offer.title = 'Changed'
        offer.save()
        offer.refresh_from_db()
        self.assertGreater(offer.updated_at, first)


class OfferDetailModelTest(TestCase):
    """Behaviour of the OfferDetail model and its link to Offer."""

    def setUp(self):
        self.user = create_business_user()
        self.offer = create_offer(self.user)

    def test_create_detail_with_required_fields(self):
        """A detail stores its title and offer_type."""
        detail = create_detail(self.offer)
        self.assertEqual(detail.title, 'Basic Design')
        self.assertEqual(detail.offer_type, 'basic')

    def test_three_offer_types_per_offer(self):
        """basic, standard and premium can coexist on one offer."""
        create_detail(self.offer, offer_type='basic')
        create_detail(self.offer, offer_type='standard')
        create_detail(self.offer, offer_type='premium')
        self.assertEqual(self.offer.details.count(), 3)

    def test_features_round_trips_as_list(self):
        """features is stored and reloaded as a Python list."""
        detail = create_detail(self.offer)
        detail.refresh_from_db()
        self.assertEqual(detail.features, ['Logo Design', 'Visitenkarte'])

    def test_price_is_stored_as_decimal(self):
        """price is reloaded as a Decimal, not a float."""
        detail = create_detail(self.offer)
        detail.refresh_from_db()
        self.assertIsInstance(detail.price, Decimal)

    def test_detail_str_includes_type(self):
        """The string representation of a detail names its offer_type."""
        detail = create_detail(self.offer)
        self.assertEqual(str(detail), 'Basic Design (basic)')

    def test_invalid_offer_type_fails_validation(self):
        """full_clean rejects an offer_type outside the choices."""
        detail = OfferDetail(
            offer=self.offer,
            title='Bad',
            revisions=1,
            delivery_time_in_days=1,
            price=Decimal('1.00'),
            features=[],
            offer_type='gold',
        )
        with self.assertRaises(ValidationError):
            detail.full_clean()

    def test_duplicate_offer_type_raises_integrity_error(self):
        """The same offer_type twice on one offer violates the constraint."""
        create_detail(self.offer, offer_type='basic')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                create_detail(self.offer, offer_type='basic')

    def test_detail_is_reachable_from_offer(self):
        """The reverse relation offer.details returns the offer's details."""
        detail = create_detail(self.offer)
        self.assertIn(detail, self.offer.details.all())

    def test_cascade_delete_removes_details(self):
        """Deleting an offer deletes its details (on_delete=CASCADE)."""
        create_detail(self.offer)
        self.offer.delete()
        self.assertEqual(OfferDetail.objects.count(), 0)