from rest_framework_simplejwt.authentication import default_user_authentication_rule
from .access import get_access_state


def ready_user_authentication_rule(user):
    return default_user_authentication_rule(user) and get_access_state(user) == 'ready'