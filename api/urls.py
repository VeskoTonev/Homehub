from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import *

router = DefaultRouter()
router.register('buildings',BuildingViewSet, basename='api-building')
router.register('apartments',ApartmentViewSet, basename='api-apartment')
router.register('memberships',ApartmentMembershipViewSet, basename='api-membership')
router.register('meetings',MeetingViewSet, basename='api-meeting')
router.register('repairs',RepairRequestViewSet, basename='api-repair')
router.register('fees',MonthlyFeeViewSet, basename='api-fee')
router.register('payments',PaymentViewSet, basename='api-payments')

urlpatterns = [
    path('',include(router.urls))
]