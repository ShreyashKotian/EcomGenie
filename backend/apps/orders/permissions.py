from __future__ import annotations

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request


class IsOwner(BasePermission):
    """
    Enforces strict object-level ownership for user-bound resources (Cart, CartItem, Order).
    Must be paired with user-scoped get_queryset() filters to prevent IDOR on list/lookup queries.
    """

    def has_object_permission(self, request: Request, view: Any, obj: Any) -> bool:
        if not request.user or not request.user.is_authenticated:
            return False

        owner = getattr(obj, "user", None)
        if owner is None and hasattr(obj, "cart"):
            owner = obj.cart.user
        return owner == request.user
