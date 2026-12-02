from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from .access import get_access_state
from django.contrib.auth import get_user_model


class ReadyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        if get_access_state(user) != 'ready':
            raise AuthenticationFailed('Account is not ready for API access.')

        return super().get_token(user)


class SafeTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        try:
            return super().validate(attrs)

        except get_user_model().DoesNotExist as error:
            raise AuthenticationFailed(self.error_messages['no_active_account'], code='no_active_account') from error