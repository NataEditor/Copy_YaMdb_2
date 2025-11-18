from rest_framework import permissions
from rest_framework.exceptions import PermissionDenied

from users.models import User


class IsAnonymousReadOnly(permissions.BasePermission):
    """
    Анонимные пользователи могут только просматривать данные.
    """
    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS


class IsAuthenticatedAndOwner(permissions.BasePermission):
    """
    Зарегистрированные пользователи могут управлять только своими объектами.
    """
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.author == request.user


class IsAdminOrModerator(permissions.BasePermission):
    """
    Администраторы и модераторы могут управлять любыми объектами.
    """
    def has_object_permission(self, request, view, obj):
        return request.user.is_authenticated and (request.user.is_admin or request.user.is_moderator)