# Coderr — Backend

REST API for **Coderr**, a freelancer marketplace where **business** users publish service offers
and **customer** users book them and leave reviews. Built with Django and Django REST Framework.
This repository contains the backend only; the matching frontend lives in a separate repository.

## Features

- Token-authenticated REST API (Django REST Framework).
- Custom user model with a `type` field (`customer` / `business`).
- Separate `Profile` model (OneToOne with the user) holding name, contact data and a profile picture.
- Offers with three pricing tiers (basic / standard / premium) as nested `OfferDetail` rows.
- Orders that **snapshot** the chosen offer detail at creation time, so an order stays accurate even
  if the underlying offer changes or is deleted.
- Reviews with a one-review-per-business-user constraint and a 1–5 rating.
- Aggregated platform statistics endpoint (`/api/base-info/`).
- Filtering, search and ordering on offers and reviews; page-size-6 pagination on the offer list.

## Tech stack

- Python 3.12+
- Django 6.0.5
- Django REST Framework 3.17.1
- django-filter, django-cors-headers, Pillow
- SQLite (development database)
- Token authentication (`rest_framework.authtoken`)

## Getting started

### 1. Clone and enter the project

```bash
git clone <your-repo-url>
cd coderr-backend
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
# Windows (PowerShell):
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables (REQUIRED)

The project reads `SECRET_KEY`, `DEBUG` and `ALLOWED_HOSTS` from a `.env` file and will **not start
without them**. Copy the template and fill in a secret key:

```bash
# Windows (PowerShell):
copy .env.example .env
# macOS / Linux:
cp .env.example .env
```

Generate a `SECRET_KEY` and paste it into `.env`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 5. Apply migrations

```bash
python manage.py migrate
```

### 6. (Optional) Create an admin user

```bash
python manage.py createsuperuser
```

When prompted, set the custom `type` field to `customer` or `business`.

### 7. Run the development server

```bash
python manage.py runserver
```

The API is now available at `http://127.0.0.1:8000/`. The Django admin is at
`http://127.0.0.1:8000/admin/`.

## Frontend connection

The frontend expects:

- `API_BASE_URL = "http://127.0.0.1:8000/api/"`
- `STATIC_BASE_URL = "http://127.0.0.1:8000/"`

CORS is pre-configured for the Live Server ports `5500` and `5501` (see `CORS_ALLOWED_ORIGINS` in
`core/settings.py`).

## Running the tests

The project ships with a fast test settings module (in-memory database, MD5 password hasher):

```bash
python manage.py test --settings=core.test_settings
```

Measure coverage with the `coverage` tool:

```bash
coverage run --source='.' manage.py test --settings=core.test_settings
coverage report
```

## API endpoints

| Method            | Path                                         | Purpose                                  |
| ----------------- | -------------------------------------------- | ---------------------------------------- |
| POST              | `/api/registration/`                         | Register a user, returns an auth token   |
| POST              | `/api/login/`                                | Log in, returns an auth token            |
| GET / PATCH       | `/api/profile/{pk}/`                         | Read / update a single profile           |
| GET               | `/api/profiles/business/`                    | List all business profiles               |
| GET               | `/api/profiles/customer/`                    | List all customer profiles               |
| GET / POST        | `/api/offers/`                               | List (public) / create offers            |
| GET / PATCH / DEL | `/api/offers/{id}/`                          | Retrieve / update / delete an offer      |
| GET               | `/api/offerdetails/{id}/`                    | Retrieve a single offer detail           |
| GET / POST        | `/api/orders/`                               | List own orders / create an order        |
| PATCH / DELETE    | `/api/orders/{id}/`                          | Update status / delete (admin)           |
| GET               | `/api/order-count/{business_user_id}/`       | Count in-progress orders                 |
| GET               | `/api/completed-order-count/{business_user_id}/` | Count completed orders               |
| GET / POST        | `/api/reviews/`                              | List / create reviews                    |
| PATCH / DELETE    | `/api/reviews/{id}/`                          | Update / delete a review                 |
| GET               | `/api/base-info/`                            | Platform statistics (public)             |

## Database schema

![Coderr ER diagram](docs/er-diagram.png)

## Project structure

```
core/            # project package: settings, root urls, wsgi/asgi
auth_app/        # custom user model + registration/login
profile_app/     # profile model + profile endpoints
offer_app/       # offers + offer details
order_app/       # orders (snapshot) + order-count endpoints
review_app/      # reviews
base_info_app/   # aggregated platform statistics
```

Each app keeps its API layer in an `api/` package (`serializers.py`, `views.py`, `urls.py`,
`permissions.py`, etc.).

## Notes on behavior

- `average_rating` in `/api/base-info/` is rounded to one decimal and returns `0.0` on an empty
  database (never `null`).
- `business_profile_count` counts **profiles** of business users, so a business superuser created via
  `createsuperuser` (which has no profile) is not miscounted.
- `revisions = -1` on an offer detail means **unlimited revisions** and is accepted.
- DecimalFields serialize as JSON numbers (`COERCE_DECIMAL_TO_STRING = False`).
- The development database (`db.sqlite3`) and the `media/` folder are git-ignored and never committed.
