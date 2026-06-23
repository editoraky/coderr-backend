"""Tests for the Order model.

Covers the copied snapshot fields, the two ForeignKeys to User with
their distinct reverse relations, the status default and choices
validation, JSON and Decimal storage, and cascade deletion.
"""
from decimal import Decimal
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from offer_app.models import Offer, OfferDetail
from order_app.models import Order

User = get_user_model()



def create_users():
    """Create and return a (customer, business) user pair."""
    customer = User.objects.create_user(
        username='cust',
        password='testpass123',
        email='cust@coderr.de',
        type='customer',
    )
    business = User.objects.create_user(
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
    return Order.objects.create(
        customer_user=customer, business_user=business, **defaults
    )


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


class OrderEndpointTestBase(APITestCase):
    """Shared helpers for order endpoint tests: user, token, header."""

    def _create_user(self, username, user_type):
        """Create a user with type; return (user, token)."""
        user = User.objects.create_user(
            username=username, email=f'{username}@coderr.de',
            password='pass1234', type=user_type,
        )
        return user, Token.objects.create(user=user)

    def _authenticate(self, token):
        """Set the token header for the test client."""
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)


class OrderListEndpointTests(OrderEndpointTestBase):
    """Tests for GET /api/orders/ (sub-phase 6.1, read path).

    Covers: 401 anonymous, role-based queryset (customer sees their
    own, business sees theirs, uninvolved users see none), a flat
    array (not paginated), plus the 12 order fields.
    """

    def setUp(self):
        self.customer, self.customer_token = self._create_user(
            'cust', 'customer'
        )
        self.business, self.business_token = self._create_user(
            'biz', 'business'
        )
        self.other, self.other_token = self._create_user(
            'other_cust', 'customer'
        )
        self.uninvolved, self.uninvolved_token = self._create_user(
            'nobody', 'customer'
        )
        self.order_a = self._create_order(self.customer, self.business)
        self.order_b = self._create_order(self.other, self.business)
        self.url = reverse('order-list')

    def _create_order(self, customer, business):
        """Create an order (fixed snapshot fields, status in_progress).

        ASSUMPTION (from the documented fields + memory): Order has
        customer_user, business_user, title, revisions,
        delivery_time_in_days, price, features, offer_type, status.
        If a field name differs, adjust here.
        """
        return Order.objects.create(
            customer_user=customer, business_user=business,
            title='Logo Design', revisions=3, delivery_time_in_days=5,
            price=150, features=['Logo', 'Visitenkarten'],
            offer_type='basic', status='in_progress',
        )

    def test_list_requires_authentication(self):
        self.client.credentials()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_as_customer_returns_only_own_orders(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['customer_user'], self.customer.id)

    def test_list_as_business_returns_orders_where_business(self):
        self._authenticate(self.business_token)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_list_uninvolved_user_sees_no_orders(self):
        self._authenticate(self.uninvolved_token)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_list_is_not_paginated(self):
        self._authenticate(self.business_token)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

    def test_order_has_twelve_fields(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected = {
            'business_user', 'created_at', 'customer_user',
            'delivery_time_in_days',
            'features', 'id', 'offer_type', 'price', 'revisions', 'status',
            'title', 'updated_at',
        }
        self.assertEqual(set(response.data[0].keys()), expected)


class OrderCreateEndpointTests(OrderEndpointTestBase):
    """Tests for POST /api/orders/ (sub-phase 6.2, write path, snapshot).

    Covers: 201 happy path, snapshot of the OfferDetail fields,
    derived customer_user/business_user/status, 401 anonymous, 403
    (not a customer), 400 (offer_detail_id missing/not an integer),
    404 (valid id, no record).
    """

    def setUp(self):
        self.url = reverse('order-list')
        self.customer, self.customer_token = self._create_user(
            'cust', 'customer'
        )
        self.business, self.business_token = self._create_user(
            'biz', 'business'
        )
        self.offer = Offer.objects.create(
            user=self.business, title='Logo Design',
            description='Ein Logo-Paket.',
        )
        self.offer_detail = OfferDetail.objects.create(
            offer=self.offer, title='Basic Design', revisions=3,
            delivery_time_in_days=5, price=150,
            features=['Logo Design', 'Visitenkarten'], offer_type='basic',
        )

    def test_create_order_as_customer_returns_201(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_order_persists_one_row(self):
        self._authenticate(self.customer_token)
        self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(Order.objects.count(), 1)

    def test_create_order_response_has_twelve_fields(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        expected = {
            'id', 'customer_user', 'business_user', 'title', 'revisions',
            'delivery_time_in_days', 'price', 'features', 'offer_type',
            'status', 'created_at', 'updated_at',
        }
        self.assertEqual(set(response.data.keys()), expected)

    def test_create_order_snapshots_offer_detail_fields(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(response.data['title'], self.offer_detail.title)
        self.assertEqual(
            response.data['revisions'], self.offer_detail.revisions
        )
        self.assertEqual(
            response.data['delivery_time_in_days'],
            self.offer_detail.delivery_time_in_days,
        )
        self.assertEqual(response.data['price'], self.offer_detail.price)
        self.assertEqual(response.data['features'], self.offer_detail.features)
        self.assertEqual(
            response.data['offer_type'], self.offer_detail.offer_type
        )

    def test_create_order_derives_business_user_from_offer(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(response.data['business_user'], self.business.id)

    def test_create_order_sets_customer_user_from_request(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(response.data['customer_user'], self.customer.id)

    def test_create_order_sets_status_in_progress(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(response.data['status'], 'in_progress')

    def test_create_order_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_order_as_business_returns_403(self):
        self._authenticate(self.business_token)
        response = self.client.post(
            self.url, {'offer_detail_id': self.offer_detail.id}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_order_missing_offer_detail_id_returns_400(self):
        self._authenticate(self.customer_token)
        response = self.client.post(self.url, {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_order_non_integer_offer_detail_id_returns_400(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': 'abc'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_order_unknown_offer_detail_id_returns_404(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, {'offer_detail_id': 99999}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class OrderStatusUpdateEndpointTests(OrderEndpointTestBase):
    """Tests for PATCH and DELETE /api/orders/{id}/ (sub-phase 6.3).

    PATCH (status update): 200 happy path, persisted status, 12
    fields, snapshot fields unchanged, 401 anonymous, 403 (customer
    / other business), 400 (invalid status / foreign field), 404
    unknown, 405 (PUT not allowed).
    DELETE: 204 (admin), order removed, 401 anonymous, 403 (not
    staff), 404 unknown.
    """

    def setUp(self):
        self.customer, self.customer_token = self._create_user(
            'cust', 'customer'
        )
        self.business, self.business_token = self._create_user(
            'biz', 'business'
        )
        self.other_business, self.other_business_token = self._create_user(
            'biz2', 'business'
        )
        self.admin, self.admin_token = self._create_user('admin', 'customer')
        self.admin.is_staff = True
        self.admin.save()
        self.order = create_order(self.customer, self.business)
        self.url = reverse('order-detail', args=[self.order.id])

    # --- PATCH ---

    def test_patch_status_as_business_returns_200(self):
        self._authenticate(self.business_token)
        response = self.client.patch(
            self.url, {'status': 'completed'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_patch_persists_new_status(self):
        self._authenticate(self.business_token)
        self.client.patch(self.url, {'status': 'completed'}, format='json')
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, 'completed')

    def test_patch_response_has_twelve_fields(self):
        self._authenticate(self.business_token)
        response = self.client.patch(
            self.url, {'status': 'completed'}, format='json'
        )
        expected = {
            'id', 'customer_user', 'business_user', 'title', 'revisions',
            'delivery_time_in_days', 'price', 'features', 'offer_type',
            'status', 'created_at', 'updated_at',
        }
        self.assertEqual(set(response.data.keys()), expected)

    def test_patch_does_not_change_snapshot_fields(self):
        self._authenticate(self.business_token)
        self.client.patch(self.url, {'status': 'completed'}, format='json')
        self.order.refresh_from_db()
        self.assertEqual(self.order.title, 'Logo Design')
        self.assertEqual(self.order.price, Decimal('150.00'))

    def test_patch_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.patch(
            self.url, {'status': 'completed'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_as_customer_returns_403(self):
        self._authenticate(self.customer_token)
        response = self.client.patch(
            self.url, {'status': 'completed'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_as_other_business_returns_403(self):
        self._authenticate(self.other_business_token)
        response = self.client.patch(
            self.url, {'status': 'completed'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patch_invalid_status_returns_400(self):
        self._authenticate(self.business_token)
        response = self.client.patch(
            self.url, {'status': 'shipped'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_foreign_field_returns_400(self):
        self._authenticate(self.business_token)
        response = self.client.patch(
            self.url, {'status': 'completed', 'price': 1}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_patch_unknown_order_returns_404(self):
        self._authenticate(self.business_token)
        url = reverse('order-detail', args=[99999])
        response = self.client.patch(
            url, {'status': 'completed'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_put_is_not_allowed(self):
        self._authenticate(self.business_token)
        response = self.client.put(
            self.url, {'status': 'completed'}, format='json'
        )
        self.assertEqual(
            response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED
        )

    # --- DELETE ---

    def test_delete_as_admin_returns_204(self):
        self._authenticate(self.admin_token)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_removes_order(self):
        self._authenticate(self.admin_token)
        self.client.delete(self.url)
        self.assertEqual(Order.objects.count(), 0)

    def test_delete_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_as_non_admin_returns_403(self):
        self._authenticate(self.business_token)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_unknown_order_returns_404(self):
        self._authenticate(self.admin_token)
        url = reverse('order-detail', args=[99999])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class OrderCountEndpointTests(OrderEndpointTestBase):
    """Tests for GET /api/order-count/{id}/ and
    /api/completed-order-count/{id}/ (6.4).

    order-count counts in_progress, completed-order-count counts
    completed - per business user. Covers: 200, correct counting,
    per-business isolation, 401 anonymous, 404 (unknown ID /
    customer ID).
    """

    def setUp(self):
        self.business, self.business_token = self._create_user(
            'biz', 'business'
        )
        self.customer, self.customer_token = self._create_user(
            'cust', 'customer'
        )
        self.other_business, self.other_business_token = self._create_user(
            'biz2', 'business'
        )
        create_order(self.customer, self.business, status='in_progress')
        create_order(self.customer, self.business, status='in_progress')
        create_order(self.customer, self.business, status='completed')
        create_order(self.customer, self.business, status='cancelled')
        create_order(self.customer, self.other_business, status='in_progress')
        self.count_url = reverse('order-count', args=[self.business.id])
        self.completed_url = reverse(
            'completed-order-count', args=[self.business.id]
        )

    # --- order-count (in_progress) ---

    def test_order_count_returns_200(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.count_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_order_count_returns_in_progress_count(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.count_url)
        self.assertEqual(response.data, {'order_count': 2})

    def test_order_count_is_per_business(self):
        self._authenticate(self.customer_token)
        url = reverse('order-count', args=[self.other_business.id])
        response = self.client.get(url)
        self.assertEqual(response.data, {'order_count': 1})

    def test_order_count_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.get(self.count_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_order_count_unknown_user_returns_404(self):
        self._authenticate(self.customer_token)
        url = reverse('order-count', args=[99999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_order_count_customer_id_returns_404(self):
        self._authenticate(self.customer_token)
        url = reverse('order-count', args=[self.customer.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- completed-order-count (completed) ---

    def test_completed_order_count_returns_200(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.completed_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_completed_order_count_returns_completed_count(self):
        self._authenticate(self.customer_token)
        response = self.client.get(self.completed_url)
        self.assertEqual(response.data, {'completed_order_count': 1})

    def test_completed_order_count_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.get(self.completed_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_completed_order_count_unknown_user_returns_404(self):
        self._authenticate(self.customer_token)
        url = reverse('completed-order-count', args=[99999])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)