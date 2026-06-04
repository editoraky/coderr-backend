"""Tests for the Order model.

Covers the copied snapshot fields, the two ForeignKeys to User with
their distinct reverse relations, the status default and choices
validation, JSON and Decimal storage, and cascade deletion.
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from order_app.models import Order


def create_users():
    """Create and return a (customer, business) user pair."""
    user_model = get_user_model()
    customer = user_model.objects.create_user(
        username='cust',
        password='testpass123',
        email='cust@coderr.de',
        type='customer',
    )
    business = user_model.objects.create_user(
        username='biz',
        password='testpass123',
        email='biz@coderr.de',
        type='business',
    )
    return customer, business


def create_order(customer, business, **overrides):
    """Create an Order between the two users, allowing field overrides."""
    defaults = {
        'title': 'Logo Design',
        'revisions': 3,
        'delivery_time_in_days': 5,
        'price': Decimal('150.00'),
        'features': ['Logo Design', 'Visitenkarten'],
        'offer_type': 'basic',
    }
    defaults.update(overrides)
    return Order.objects.create(customer_user=customer, business_user=business, **defaults)


class OrderModelTest(TestCase):
    """Behaviour of the Order model and its links to User."""

    def setUp(self):
        self.customer, self.business = create_users()
        self.order = create_order(self.customer, self.business)

    def test_create_order_stores_snapshot_fields(self):
        """An order stores the copied title and offer_type."""
        self.assertEqual(self.order.title, 'Logo Design')
        self.assertEqual(self.order.offer_type, 'basic')

    def test_order_links_customer_and_business(self):
        """An order references both its customer and its business user."""
        self.assertEqual(self.order.customer_user, self.customer)
        self.assertEqual(self.order.business_user, self.business)

    def test_status_defaults_to_in_progress(self):
        """A new order without an explicit status is in_progress."""
        self.assertEqual(self.order.status, 'in_progress')

    def test_features_round_trips_as_list(self):
        """features is stored and reloaded as a Python list."""
        self.order.refresh_from_db()
        self.assertEqual(self.order.features, ['Logo Design', 'Visitenkarten'])

    def test_price_is_stored_as_decimal(self):
        """price is reloaded as a Decimal, not a float."""
        self.order.refresh_from_db()
        self.assertIsInstance(self.order.price, Decimal)

    def test_order_str_includes_status(self):
        """The string representation of an order names its status."""
        self.assertEqual(str(self.order), 'Logo Design (in_progress)')

    def test_invalid_status_fails_validation(self):
        """full_clean rejects a status outside the choices."""
        order = Order(
            customer_user=self.customer,
            business_user=self.business,
            title='X',
            revisions=1,
            delivery_time_in_days=1,
            price=Decimal('1.00'),
            features=[],
            offer_type='basic',
            status='shipped',
        )
        with self.assertRaises(ValidationError):
            order.full_clean()

    def test_orders_reachable_from_customer(self):
        """The reverse relation orders_as_customer returns placed orders."""
        self.assertIn(self.order, self.customer.orders_as_customer.all())

    def test_orders_reachable_from_business(self):
        """The reverse relation orders_as_business returns received orders."""
        self.assertIn(self.order, self.business.orders_as_business.all())

    def test_deleting_customer_cascades_to_order(self):
        """Deleting the customer deletes the order (on_delete=CASCADE)."""
        self.customer.delete()
        self.assertEqual(Order.objects.count(), 0)

    def test_deleting_business_cascades_to_order(self):
        """Deleting the business deletes the order (on_delete=CASCADE)."""
        self.business.delete()
        self.assertEqual(Order.objects.count(), 0)