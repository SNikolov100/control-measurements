from rest_framework.permissions import SAFE_METHODS
from accounts.api_permissions import IsReadyUser


class CanViewInspections(IsReadyUser):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        if request.method not in SAFE_METHODS:
            return False

        return request.user.has_perm('inspections.view_inspection')


class CanPerformInspectionAction(IsReadyUser):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        if request.method not in ('POST', 'OPTIONS'):
            return False

        required_permission = getattr(view, 'required_action_permission', None)

        if not required_permission:
            return False

        return request.user.has_perm(required_permission)