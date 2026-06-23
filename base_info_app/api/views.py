"""View for the platform statistics endpoint (GET /api/base-info/)."""
from django.db.models import Avg

from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from offer_app.models import Offer
from profile_app.models import Profile
from review_app.models import Review


class BaseInfoView(APIView):
    """Return platform-wide statistics, readable without authentication."""

    permission_classes = [AllowAny]

    def get(self, request):
        """Aggregate the four platform counts and return them as JSON."""
        average = Review.objects.aggregate(value=Avg('rating'))['value']
        business_count = Profile.objects.filter(user__type='business').count()
        data = {
            'review_count': Review.objects.count(),
            'average_rating': (
                round(average, 1) if average is not None else 0.0
            ),
            'business_profile_count': business_count,
            'offer_count': Offer.objects.count(),
        }
        return Response(data)