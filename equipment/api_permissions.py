from rest_framework.permissions import SAFE_METHODS
from accounts.api_permissions import IsReadyUser


class CanManageEquipmentTypes(IsReadyUser):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False

        user = request.user

        if request.method in SAFE_METHODS:
            return user.has_perm('equipment.view_equipmenttype')

        if request.method == 'POST':
            return user.has_perm('equipment.add_equipmenttype')

        if request.method in ('PUT', 'PATCH'):
            return user.has_perm('equipment.change_equipmenttype')

        if request.method == 'DELETE':
            return user.has_perm('equipment.delete_equipmenttype')

        return False