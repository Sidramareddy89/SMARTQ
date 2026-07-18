"""
Role-based DRF permission classes for SmartQ.

Usage in any view:
    from api.permissions import IsCustomer, IsProvider, IsAdmin

    class SomeView(APIView):
        permission_classes = [IsAuthenticated, IsCustomer]
"""

from rest_framework.permissions import BasePermission


class IsCustomer(BasePermission):
    """Allow access only to users with role == CUSTOMER."""
    message = "Only customers can access this endpoint."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'CUSTOMER'
        )


class IsProvider(BasePermission):
    """Allow access only to users with role == PROVIDER."""
    message = "Only providers can access this endpoint."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'PROVIDER'
        )


class IsBusinessOwner(BasePermission):
    """Allow access only to users with role == BUSINESS."""
    message = "Only business owners can access this endpoint."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'BUSINESS'
        )


class IsAdmin(BasePermission):
    """Allow access only to users with role == ADMIN."""
    message = "Only admins can access this endpoint."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == 'ADMIN'
        )


class IsProviderOrBusiness(BasePermission):
    """Allow access to either PROVIDER or BUSINESS roles."""
    message = "Only providers or business owners can access this endpoint."

    def has_permission(self, request, view):
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role in ('PROVIDER', 'BUSINESS')
        )
