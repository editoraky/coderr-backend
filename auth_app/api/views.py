from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from auth_app.api.serializers import LoginSerializer, RegistrationSerializer


def build_auth_response(user, token):
    """Return the token-and-user payload shared by registration and login."""
    return {
        'token': token.key,
        'username': user.username,
        'email': user.email,
        'user_id': user.id,
    }


class RegistrationView(APIView):
    """POST /api/registration/ - create a user and return an auth token."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Validate the payload, create the user, and return its token."""
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, _ = Token.objects.get_or_create(user=user)
        return Response(
            build_auth_response(user, token),
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """POST /api/login/ - authenticate a user and return an auth token."""

    permission_classes = [AllowAny]

    def post(self, request):
        """Validate the credentials and return the user's token."""
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token, _ = Token.objects.get_or_create(user=user)
        return Response(build_auth_response(user, token))
