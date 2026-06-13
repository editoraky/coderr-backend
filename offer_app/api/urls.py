from django.urls import include, path
from rest_framework.routers import DefaultRouter

from offer_app.api.views import OfferDetailRetrieveView, OfferViewSet

router = DefaultRouter()
router.register(r"offers", OfferViewSet, basename="offer")

urlpatterns = [
    path("", include(router.urls)),
    path(
        "offerdetails/<int:pk>/",
        OfferDetailRetrieveView.as_view(),
        name="offerdetail-detail",
    ),
]