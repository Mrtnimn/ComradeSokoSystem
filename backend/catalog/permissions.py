from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Allow read-only access to anyone, but only the listing seller can mutate it."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and obj.seller_id == request.user.id)
