"""Management command that fills an empty Coderr instance with demo data.

Creates business and customer users with profiles, tiered offers, orders
and reviews, so `GET /api/base-info/` reports meaningful numbers instead
of zeroes and the offer list has something to show.

The command is idempotent and purely additive: every object is looked up
by its natural key first, so running it twice changes nothing and no
existing record is ever modified or deleted.

Demo accounts get an unusable password by default and therefore cannot be
logged into. Pass --password to make them usable for a walkthrough.

Usage:
    python manage.py seed_demo
    python manage.py seed_demo --dry-run
    python manage.py seed_demo --password <password>
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from offer_app.models import Offer, OfferDetail
from order_app.models import Order
from profile_app.models import Profile
from review_app.models import Review

from . import _demo_data as data

User = get_user_model()


class Command(BaseCommand):
    """Seed the database with a realistic set of demo records."""

    help = 'Create demo users, offers, orders and reviews (idempotent).'

    def add_arguments(self, parser):
        """Register the command line options."""
        parser.add_argument(
            '--password',
            help='Password for demo accounts. Omitted: not loggable.',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Report what would be created without writing.',
        )

    def handle(self, *args, **options):
        """Run every seeding step inside a single transaction."""
        self.created = {}
        self.dry_run = options['dry_run']
        password = options.get('password')
        try:
            with transaction.atomic():
                self._seed_all(password)
                if self.dry_run:
                    raise _Rollback()
        except _Rollback:
            self.stdout.write(self.style.WARNING('Dry run, rolled back.'))
        self._report()

    def _seed_all(self, password):
        """Create the records in dependency order."""
        businesses = self._seed_users(data.BUSINESSES, 'business', password)
        customers = self._seed_customers(password)
        offers = self._seed_offers(businesses)
        self._seed_orders(customers, businesses, offers)
        self._seed_reviews(customers, businesses)

    def _seed_users(self, rows, user_type, password):
        """Create business users and their profiles, keyed by username."""
        users = {}
        for name, first, last, city, tel, hours, about in rows:
            user = self._get_or_create_user(name, user_type, password)
            users[name] = user
            self._ensure_profile(user, first, last, city, tel, hours, about)
        return users

    def _seed_customers(self, password):
        """Create customer users and their (leaner) profiles."""
        users = {}
        for name, first, last, city, tel in data.CUSTOMERS:
            user = self._get_or_create_user(name, 'customer', password)
            users[name] = user
            self._ensure_profile(user, first, last, city, tel, '', '')
        return users

    def _get_or_create_user(self, username, user_type, password):
        """Return the named user, creating it on first run."""
        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                'email': f'{username}@demo.coderr.local',
                'type': user_type,
            },
        )
        if created:
            self._set_password(user, password)
            self._count(f'{user_type} users')
        return user

    def _set_password(self, user, password):
        """Give the account a usable password only when one was passed."""
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(update_fields=['password'])

    def _ensure_profile(self, user, first, last, city, tel, hours, about):
        """Create the profile for a user if it does not exist yet."""
        _, created = Profile.objects.get_or_create(
            user=user,
            defaults={
                'first_name': first,
                'last_name': last,
                'location': city,
                'tel': tel,
                'working_hours': hours,
                'description': about,
            },
        )
        if created:
            self._count('profiles')

    def _seed_offers(self, businesses):
        """Create every offer with its three pricing tiers."""
        offers = {}
        for username, rows in data.OFFERS.items():
            owner = businesses[username]
            offers[username] = [
                self._create_offer(owner, row) for row in rows
            ]
        return offers

    def _create_offer(self, owner, row):
        """Create one offer plus its tiers, keyed by owner and title."""
        title, description, price, days = row
        offer, created = Offer.objects.get_or_create(
            user=owner,
            title=title,
            defaults={'description': description},
        )
        if created:
            self._count('offers')
        self._ensure_tiers(offer, title, price, days)
        return offer

    def _ensure_tiers(self, offer, title, base_price, base_days):
        """Derive the basic/standard/premium tiers from the base values."""
        for kind, price_f, day_f, revisions, label in data.TIER_FACTORS:
            _, created = OfferDetail.objects.get_or_create(
                offer=offer,
                offer_type=kind,
                defaults=self._tier_values(
                    title, label, base_price, base_days,
                    price_f, day_f, revisions, kind,
                ),
            )
            if created:
                self._count('offer tiers')

    def _tier_values(self, title, label, price, days, price_f, day_f,
                     revisions, kind):
        """Build the field values for a single pricing tier."""
        return {
            'title': f'{title} - {label}',
            'revisions': revisions,
            'delivery_time_in_days': max(1, round(days * day_f)),
            'price': Decimal(str(round(price * price_f, 2))),
            'features': list(data.TIER_FEATURES[kind]),
            'offer_type': kind,
        }

    def _seed_orders(self, customers, businesses, offers):
        """Create orders by snapshotting a tier of the chosen offer."""
        for buyer, seller, index, status in data.ORDERS:
            offer = offers[seller][index]
            tier = offer.details.filter(offer_type='standard').first()
            if tier is None:
                continue
            self._create_order(
                customers[buyer], businesses[seller], tier, status,
            )

    def _create_order(self, customer, business, tier, status):
        """Create one order, identified by its participants and title."""
        _, created = Order.objects.get_or_create(
            customer_user=customer,
            business_user=business,
            title=tier.title,
            defaults=self._order_snapshot(tier, status),
        )
        if created:
            self._count('orders')

    def _order_snapshot(self, tier, status):
        """Copy the tier's terms, mirroring how the API creates orders."""
        return {
            'revisions': tier.revisions,
            'delivery_time_in_days': tier.delivery_time_in_days,
            'price': tier.price,
            'features': list(tier.features),
            'offer_type': tier.offer_type,
            'status': status,
        }

    def _seed_reviews(self, customers, businesses):
        """Create one review per (reviewer, business) pair."""
        for reviewer, business, rating, text in data.REVIEWS:
            _, created = Review.objects.get_or_create(
                reviewer=customers[reviewer],
                business_user=businesses[business],
                defaults={'rating': rating, 'description': text},
            )
            if created:
                self._count('reviews')

    def _count(self, label):
        """Tally a created object for the closing report."""
        self.created[label] = self.created.get(label, 0) + 1

    def _report(self):
        """Print what was created and the resulting platform totals."""
        if not self.created:
            self.stdout.write(self.style.SUCCESS(
                'Nothing to do, demo data is already present.'))
        for label, count in sorted(self.created.items()):
            self.stdout.write(f'  {count:>3} {label}')
        if not self.dry_run:
            self._report_totals()

    def _report_totals(self):
        """Echo the four numbers that GET /api/base-info/ will return."""
        businesses = Profile.objects.filter(user__type='business').count()
        self.stdout.write(self.style.SUCCESS(
            f'\nbase-info now reports: {Offer.objects.count()} offers, '
            f'{Review.objects.count()} reviews, '
            f'{businesses} business profiles.'))


class _Rollback(Exception):
    """Raised to abort the transaction after a dry run."""
