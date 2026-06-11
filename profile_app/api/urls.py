"""
URL-Routen der Profile-API.

Bildet die drei Profile-Endpoints auf ihre Views ab. Die Namen
(profile-detail, profiles-business, profiles-customer) werden in
den Tests über reverse() referenziert.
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