"""URL routes of the profile API.

Maps the three profile endpoints to their views. The names
(profile-detail, profiles-business, profiles-customer) are referenced
in the tests via reverse().
"""
from django.urls import path

from profile_app.api.views import (
    BusinessProfileListView,
    CustomerProfileListView,
    ProfileDetailView,
)

urlpatterns = [
    path(
        'profile/<int:pk>/',
        ProfileDetailView.as_view(),
        name='profile-detail',
    ),
    path(
        'profiles/business/',
        BusinessProfileListView.as_view(),
        name='profiles-business',
    ),
    path(
        'profiles/customer/',
        CustomerProfileListView.as_view(),
        name='profiles-customer',
    ),
]