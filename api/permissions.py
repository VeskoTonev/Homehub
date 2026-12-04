
from rest_framework.permissions import BasePermission, SAFE_METHODS
from buildings.models import ApartmentMembership


def is_building_manager(user):
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or user.groups.filter(name='Building Managers').exists()

class IsBuildingManagerOrReadOnly(BasePermission):

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return is_building_manager(request.user)

class IsBuildingManager(BasePermission):

    def has_permission(self, request, view):
        return is_building_manager(request.user)

class CanAccessApartmentObject(BasePermission):

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_superuser:
            return True

        building = getattr(obj,'building',None)
        if building is None and hasattr(obj, 'apartment'):
            building = obj.apartment.building
        if building is None and hasattr(obj, 'monthly_fee'):
            building = obj.monthly_fee.apartment.building

        if building and building.manager_id == user.id:
            return True

        apartment = getattr(obj, 'apartment', None)
        if apartment is None and hasattr(obj, 'monthly_fee'):
            apartment = obj.monthly_fee.apartment

        if apartment is not None:
            return ApartmentMembership.objects.filter(
                user=user,
                apartment=apartment,
                is_active=True
            ).exists()

        if building is not None:
            return ApartmentMembership.objects.filter(
                user=user,
                apartment__building=apartment,
                is_active=True
            ).exists()


        return False
