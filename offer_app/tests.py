"""Tests for the Offer and OfferDetail models.

Covers field defaults, the 1:n relationship, the composite unique
constraint on (offer, offer_type), JSON and Decimal storage, choices
validation, and cascade deletion.
"""
import copy
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from offer_app.models import Offer, OfferDetail
from profile_app.models import Profile

User = get_user_model()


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


class OfferReadEndpointTests(APITestCase):
    def setUp(self):
        self.business_user = User.objects.create_user(
            username='biz', password='pass1234', type='business'
        )
        Profile.objects.create(
            user=self.business_user, first_name='John', last_name='Doe'
        )
        self.token = Token.objects.create(user=self.business_user)

        self.offer = Offer.objects.create(
            user=self.business_user,
            title='Website Design',
            description='Professionelles Website-Design',
        )
        self.detail_basic = OfferDetail.objects.create(
            offer=self.offer, title='Basic', revisions=2,
            delivery_time_in_days=7, price=100,
            features=['Logo'], offer_type='basic',
        )
        OfferDetail.objects.create(
            offer=self.offer, title='Standard', revisions=5,
            delivery_time_in_days=10, price=200,
            features=['Logo', 'Visitenkarte'], offer_type='standard',
        )
        OfferDetail.objects.create(
            offer=self.offer, title='Premium', revisions=10,
            delivery_time_in_days=5, price=500,
            features=['Logo', 'Visitenkarte', 'Flyer'], offer_type='premium',
        )

    def authenticate(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    # --- GET /api/offers/ (list, public) ---

    def test_list_offers_anonymous_returns_200(self):
        response = self.client.get(reverse('offer-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_list_offers_is_paginated(self):
        response = self.client.get(reverse('offer-list'))
        for key in ('count', 'next', 'previous', 'results'):
            self.assertIn(key, response.data)

    def test_list_offers_result_has_expected_fields(self):
        response = self.client.get(reverse('offer-list'))
        expected = {
            'id', 'user', 'title', 'image', 'description',
            'created_at', 'updated_at', 'details',
            'min_price', 'min_delivery_time', 'user_details',
        }
        self.assertEqual(set(response.data['results'][0].keys()), expected)

    def test_list_offers_details_are_id_url_links(self):
        response = self.client.get(reverse('offer-list'))
        detail = response.data['results'][0]['details'][0]
        self.assertEqual(set(detail.keys()), {'id', 'url'})

    def test_list_offers_user_details_fields(self):
        response = self.client.get(reverse('offer-list'))
        user_details = response.data['results'][0]['user_details']
        self.assertEqual(
            set(user_details.keys()), {'first_name', 'last_name', 'username'}
        )

    def test_list_offers_min_price_is_minimum(self):
        response = self.client.get(reverse('offer-list'))
        self.assertEqual(response.data['results'][0]['min_price'], 100)

    def test_list_offers_min_delivery_time_is_minimum(self):
        response = self.client.get(reverse('offer-list'))
        self.assertEqual(response.data['results'][0]['min_delivery_time'], 5)

    def test_list_offers_default_page_size_is_six(self):
        for index in range(7):
            Offer.objects.create(
                user=self.business_user,
                title=f'Extra {index}',
                description='x',
            )
        response = self.client.get(reverse('offer-list'))
        self.assertEqual(len(response.data['results']), 6)
        self.assertIsNotNone(response.data['next'])

    # --- GET /api/offers/{id}/ (detail, login required) ---

    def test_retrieve_offer_authenticated_returns_200(self):
        self.authenticate()
        response = self.client.get(
            reverse('offer-detail', kwargs={'pk': self.offer.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve_offer_anonymous_returns_401(self):
        response = self.client.get(
            reverse('offer-detail', kwargs={'pk': self.offer.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_retrieve_offer_has_expected_fields(self):
        self.authenticate()
        response = self.client.get(
            reverse('offer-detail', kwargs={'pk': self.offer.pk})
        )
        expected = {
            'id', 'user', 'title', 'image', 'description',
            'created_at', 'updated_at', 'details',
            'min_price', 'min_delivery_time',
        }
        self.assertEqual(set(response.data.keys()), expected)

    def test_retrieve_offer_not_found_returns_404(self):
        self.authenticate()
        response = self.client.get(
            reverse('offer-detail', kwargs={'pk': 9999})
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- GET /api/offerdetails/{id}/ (login required) ---

    def test_retrieve_offerdetail_authenticated_returns_200(self):
        self.authenticate()
        response = self.client.get(
            reverse('offerdetail-detail', kwargs={'pk': self.detail_basic.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve_offerdetail_anonymous_returns_401(self):
        response = self.client.get(
            reverse('offerdetail-detail', kwargs={'pk': self.detail_basic.pk})
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_retrieve_offerdetail_has_expected_fields(self):
        self.authenticate()
        response = self.client.get(
            reverse('offerdetail-detail', kwargs={'pk': self.detail_basic.pk})
        )
        expected = {
            'id', 'title', 'revisions', 'delivery_time_in_days',
            'price', 'features', 'offer_type',
        }
        self.assertEqual(set(response.data.keys()), expected)

    def test_retrieve_offerdetail_not_found_returns_404(self):
        self.authenticate()
        response = self.client.get(
            reverse('offerdetail-detail', kwargs={'pk': 9999})
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class OfferFilterEndpointTests(APITestCase):
    def setUp(self):
        self.creator_a = User.objects.create_user(
            username='creator_a', password='pass1234', type='business'
        )
        Profile.objects.create(
            user=self.creator_a, first_name='Anna', last_name='Alpha'
        )
        self.creator_b = User.objects.create_user(
            username='creator_b', password='pass1234', type='business'
        )
        Profile.objects.create(
            user=self.creator_b, first_name='Bert', last_name='Beta'
        )
        self.offer_web = self._make_offer(
            self.creator_a, 'Website Design Paket',
            'Professionelles Webdesign', price=100, delivery=7,
        )
        self.offer_seo = self._make_offer(
            self.creator_a, 'SEO Optimierung',
            'Suchmaschinen Ranking', price=50, delivery=14,
        )
        self.offer_logo = self._make_offer(
            self.creator_b, 'Logo Design',
            'Markenidentitaet', price=300, delivery=3,
        )

    def _make_offer(self, owner, title, description, price, delivery):
        offer = Offer.objects.create(
            user=owner, title=title, description=description
        )
        OfferDetail.objects.create(
            offer=offer, title='Basic', revisions=1,
            delivery_time_in_days=delivery, price=price,
            features=['x'], offer_type='basic',
        )
        return offer

    def test_filter_creator_id_returns_only_that_creator(self):
        response = self.client.get(
            reverse('offer-list'), {'creator_id': self.creator_a.id}
        )
        user_ids = {o['user'] for o in response.data['results']}
        self.assertEqual(response.data['count'], 2)
        self.assertEqual(user_ids, {self.creator_a.id})

    def test_filter_min_price_returns_offers_at_or_above(self):
        response = self.client.get(reverse('offer-list'), {'min_price': 100})
        self.assertEqual(response.data['count'], 2)
        for offer in response.data['results']:
            self.assertGreaterEqual(offer['min_price'], 100)

    def test_filter_max_delivery_time_returns_offers_at_or_below(self):
        response = self.client.get(
            reverse('offer-list'), {'max_delivery_time': 7}
        )
        self.assertEqual(response.data['count'], 2)
        for offer in response.data['results']:
            self.assertLessEqual(offer['min_delivery_time'], 7)

    def test_search_matches_title(self):
        response = self.client.get(reverse('offer-list'), {'search': 'Logo'})
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], self.offer_logo.id)

    def test_search_matches_description(self):
        response = self.client.get(
            reverse('offer-list'), {'search': 'Suchmaschinen'}
        )
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(response.data['results'][0]['id'], self.offer_seo.id)

    def test_ordering_by_min_price_ascending(self):
        response = self.client.get(
            reverse('offer-list'), {'ordering': 'min_price'}
        )
        prices = [offer['min_price'] for offer in response.data['results']]
        self.assertEqual(prices, sorted(prices))

    def test_ordering_by_min_price_descending(self):
        response = self.client.get(
            reverse('offer-list'), {'ordering': '-min_price'}
        )
        prices = [offer['min_price'] for offer in response.data['results']]
        self.assertEqual(prices, sorted(prices, reverse=True))


VALID_OFFER_PAYLOAD = {
    'title': 'Grafikdesign-Paket',
    'image': None,
    'description': 'Ein umfassendes Grafikdesign-Paket.',
    'details': [
        {
            'title': 'Basic Design', 'revisions': 2,
            'delivery_time_in_days': 5, 'price': 100,
            'features': ['Logo Design', 'Visitenkarte'],
            'offer_type': 'basic',
        },
        {
            'title': 'Standard Design', 'revisions': 5,
            'delivery_time_in_days': 7, 'price': 200,
            'features': ['Logo Design', 'Visitenkarte', 'Briefpapier'],
            'offer_type': 'standard',
        },
        {
            'title': 'Premium Design', 'revisions': 10,
            'delivery_time_in_days': 10, 'price': 500,
            'features': ['Logo', 'Visitenkarte', 'Briefpapier', 'Flyer'],
            'offer_type': 'premium',
        },
    ],
}


class OfferCreateEndpointTests(APITestCase):
    """Tests for POST /api/offers/ (write path, sub-phase 5.3).

    Covers: 201 happy path with response shape and DB persistence,
    the server-set user, allowed revisions=-1, 400 on a wrong detail
    count and missing required fields, plus the role gates 401
    (anonymous) and 403 (not a business user).
    """

    def setUp(self):
        self.business_user, self.business_token = self._create_user(
            'biz_user', 'business'
        )
        self.customer_user, self.customer_token = self._create_user(
            'cust_user', 'customer'
        )
        self.url = reverse('offer-list')
        self.valid_payload = copy.deepcopy(VALID_OFFER_PAYLOAD)

    def _create_user(self, username, user_type):
        """Create a user with the given type; return (user, token).

        ASSUMPTION: `type` is a field on the User model (ER fix in
        session 003). If `type` lives only on the profile for you,
        adjust here.
        """
        user = User.objects.create_user(
            username=username, email=f'{username}@coderr.de',
            password='pass1234', type=user_type,
        )
        return user, Token.objects.create(user=user)

    def _authenticate(self, token):
        """Set the token header for the test client."""
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)

    def test_create_offer_as_business_returns_201_and_full_shape(self):
        self._authenticate(self.business_token)
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        expected_keys = {'id', 'title', 'image', 'description', 'details'}
        self.assertEqual(set(response.data.keys()), expected_keys)
        self.assertEqual(len(response.data['details']), 3)

    def test_create_offer_persists_one_offer_and_three_details(self):
        self._authenticate(self.business_token)
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Offer.objects.count(), 1)
        self.assertEqual(OfferDetail.objects.count(), 3)

    def test_created_detail_has_seven_fields(self):
        self._authenticate(self.business_token)
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        detail_keys = {
            'id', 'title', 'revisions', 'delivery_time_in_days',
            'price', 'features', 'offer_type',
        }
        self.assertEqual(set(response.data['details'][0].keys()), detail_keys)

    def test_create_offer_sets_user_from_request_not_body(self):
        self._authenticate(self.business_token)
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        offer = Offer.objects.get()
        self.assertEqual(offer.user, self.business_user)

    def test_create_offer_allows_revisions_minus_one(self):
        self._authenticate(self.business_token)
        self.valid_payload['details'][0]['revisions'] = -1
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_offer_with_two_details_returns_400(self):
        self._authenticate(self.business_token)
        self.valid_payload['details'] = self.valid_payload['details'][:2]
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Offer.objects.count(), 0)

    def test_create_offer_with_four_details_returns_400(self):
        self._authenticate(self.business_token)
        self.valid_payload['details'].append(self.valid_payload['details'][0])
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Offer.objects.count(), 0)

    def test_create_offer_without_title_returns_400(self):
        self._authenticate(self.business_token)
        del self.valid_payload['title']
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_offer_with_detail_missing_price_returns_400(self):
        self._authenticate(self.business_token)
        del self.valid_payload['details'][0]['price']
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_offer_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Offer.objects.count(), 0)

    def test_create_offer_as_customer_returns_403(self):
        self._authenticate(self.customer_token)
        response = self.client.post(
            self.url, self.valid_payload, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(Offer.objects.count(), 0)


class OfferUpdateDeleteEndpointTests(APITestCase):
    """Tests for PATCH and DELETE /api/offers/{id}/ (sub-phase 5.4).

    Covers: PATCH by the owner (fields + detail update via
    offer_type, IDs unchanged), the full response shape, plus the
    gates 401 (anonymous) / 403 (other user) / 404 (unknown) for
    PATCH and DELETE.
    """

    def setUp(self):
        self.owner, self.owner_token = self._create_user(
            'owner_biz', 'business'
        )
        self.other, self.other_token = self._create_user(
            'other_biz', 'business'
        )
        self.offer = self._create_offer_with_details(self.owner)
        self.url = reverse('offer-detail', args=[self.offer.id])

    def _create_user(self, username, user_type):
        """Create a user with type; return (user, token)."""
        user = User.objects.create_user(
            username=username, email=f'{username}@coderr.de',
            password='pass1234', type=user_type,
        )
        return user, Token.objects.create(user=user)

    def _create_offer_with_details(self, owner):
        """Create an offer with 3 details (basic/standard/premium)
        for the owner."""
        offer = Offer.objects.create(
            user=owner, title='Original',
            description='Original desc', image=None,
        )
        for offer_type, price in [
            ('basic', 100), ('standard', 200), ('premium', 300)
        ]:
            OfferDetail.objects.create(
                offer=offer, title=offer_type, revisions=1,
                delivery_time_in_days=5,
                price=price, features=['feature'], offer_type=offer_type,
            )
        return offer

    def _authenticate(self, token):
        """Set the token header for the test client."""
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + token.key)

    # --- PATCH ---

    def test_patch_title_as_owner_returns_200(self):
        self._authenticate(self.owner_token)
        response = self.client.patch(
            self.url, {'title': 'Neuer Titel'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.title, 'Neuer Titel')

    def test_patch_response_has_full_offer_shape(self):
        self._authenticate(self.owner_token)
        response = self.client.patch(self.url, {'title': 'X'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected_keys = {'id', 'title', 'image', 'description', 'details'}
        self.assertEqual(set(response.data.keys()), expected_keys)
        self.assertEqual(len(response.data['details']), 3)

    def test_patch_single_detail_updates_in_place_by_offer_type(self):
        self._authenticate(self.owner_token)
        basic_before = OfferDetail.objects.get(
            offer=self.offer, offer_type='basic'
        )
        payload = {'details': [{
            'title': 'Basic neu', 'revisions': 9, 'delivery_time_in_days': 4,
            'price': 999, 'features': ['x'], 'offer_type': 'basic',
        }]}
        response = self.client.patch(self.url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            OfferDetail.objects.filter(offer=self.offer).count(), 3
        )
        basic_after = OfferDetail.objects.get(
            offer=self.offer, offer_type='basic'
        )
        self.assertEqual(basic_after.id, basic_before.id)
        self.assertEqual(basic_after.price, 999)
        standard = OfferDetail.objects.get(
            offer=self.offer, offer_type='standard'
        )
        self.assertEqual(standard.price, 200)

    def test_patch_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.patch(self.url, {'title': 'X'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_as_non_owner_returns_403(self):
        self._authenticate(self.other_token)
        response = self.client.patch(
            self.url, {'title': 'Hack'}, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.offer.refresh_from_db()
        self.assertEqual(self.offer.title, 'Original')

    def test_patch_unknown_offer_returns_404(self):
        self._authenticate(self.owner_token)
        url = reverse('offer-detail', args=[999999])
        response = self.client.patch(url, {'title': 'X'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # --- DELETE ---

    def test_delete_as_owner_returns_204(self):
        self._authenticate(self.owner_token)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Offer.objects.filter(id=self.offer.id).exists())

    def test_delete_as_non_owner_returns_403(self):
        self._authenticate(self.other_token)
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(Offer.objects.filter(id=self.offer.id).exists())

    def test_delete_anonymous_returns_401(self):
        self.client.credentials()
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_unknown_offer_returns_404(self):
        self._authenticate(self.owner_token)
        url = reverse('offer-detail', args=[999999])
        response = self.client.delete(url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_patch_detail_without_offer_type_returns_400(self):
        """A detail without offer_type cannot be matched -> 400, not 500."""
        self._authenticate(self.owner_token)
        payload = {'details': [{'title': 'Basic neu', 'price': 999}]}
        response = self.client.patch(self.url, payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)