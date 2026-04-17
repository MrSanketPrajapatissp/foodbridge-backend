from rest_framework import permissions

class IsDonor(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.user_type == 'DONOR')

class IsNGO(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.user_type in ['NGO', 'VOLUNTEER'])

class IsVerifiedNGO(permissions.BasePermission):
    message = "Your NGO account must be verified and not on cooldown to perform this action."
    def has_permission(self, request, view):
        if not bool(request.user and request.user.is_authenticated and request.user.user_type in ['NGO', 'VOLUNTEER']):
            return False
        if not hasattr(request.user, 'organization'):
            return False
        return request.user.organization.can_claim_donations()

class IsAdmin(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.user_type == 'ADMIN')

class IsOwnerOrAdmin(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser or request.user.user_type == 'ADMIN':
            return True
        # For organizations
        if hasattr(obj, 'user'):
            return obj.user == request.user
        # For donations
        if hasattr(obj, 'donor'):
            return obj.donor.user == request.user
        return False
