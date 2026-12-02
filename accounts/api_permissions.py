from rest_framework.permissions import BasePermission
from .access import get_access_state


class IsReadyUser(BasePermission):
    def has_permission(self, request, view):
        user = request.user

        return (
            user.is_authenticated
            and user.is_active
            and get_access_state(user) == 'ready'
        )