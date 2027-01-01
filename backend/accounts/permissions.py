from rest_framework.permissions import BasePermission

from .models import User


def is_scholarspot_admin(user):

    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and user.is_staff
        and user.role == User.RoleChoices.ADMIN
    )


class IsScholarSpotAdmin(BasePermission):

    message = 'Only authorized administrators can access this resource.'

    def has_permission(self, request, view):

        return is_scholarspot_admin(request.user)