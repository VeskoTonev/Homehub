from django.db import transaction
from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response

from buildings.models import Building, Apartment, ApartmentMembership
from fees.models import MonthlyFee, Payment
from fees.tasks import check_unpaid_fees_summary
from meetings.models import Meeting
from meetings.tasks import summarize_meeting_votes
from repairs.models import RepairRequest
from repairs.tasks import notify_repair_request_created
from .permissions import (
CanAccessApartmentObject,
IsBuildingManagerOrReadOnly,
is_building_manager
)
from .serializers import (
ApartmentSerializer,
ApartmentMembershipSerializer,
BuildingSerializer,
MeetingSerializer,
MonthlyFeeSerializer,
PaymentSerializer,
RepairRequestSerializer
)


class BuildingViewSet(viewsets.ModelViewSet):
    serializer_class = BuildingSerializer
    permission_classes = [IsAuthenticated, IsBuildingManagerOrReadOnly,CanAccessApartmentObject]

    def get_queryset(self):
        user = self.request.user
        qs = Building.objects.select_related('manager')
        if user.is_superuser:
            return qs
        if is_building_manager(user):
            return qs.filter(manager=user)
        building_ids = ApartmentMembership.objects.filter(
            user = user, is_active = True
        ).values_list('apartment__building_id',flat=True)
        return qs.filter(id__in=building_ids)

    def perform_create(self,serializer):
        serializer.save(manager=self.request.user)

class ApartmentViewSet(viewsets.ModelViewSet):
    serializer_class = ApartmentSerializer
    permission_classes = [IsAuthenticated, IsBuildingManagerOrReadOnly,CanAccessApartmentObject]

    def get_queryset(self):
        user = self.request.user
        qs = Apartment.objects.select_related('building')
        if user.is_superuser:
            return qs
        if is_building_manager(user):
            return qs.filter(building__manager=user)
        apt_ids = ApartmentMembership.objects.filter(
            user=user, is_active=True
        ).values_list('apartment_id', flat=True)
        return qs.filter(id__in=apt_ids)


class ApartmentMembershipViewSet(viewsets.ModelViewSet):
    serializer_class = ApartmentMembershipSerializer
    permission_classes = [IsAuthenticated, IsBuildingManagerOrReadOnly,CanAccessApartmentObject]

    def get_queryset(self):
        user = self.request.user
        qs = ApartmentMembership.objects.select_related('user','apartment','apartment__building')
        if user.is_superuser:
            return qs
        if is_building_manager(user):
            return qs.filter(apartment__building__manager=user)
        return qs.filter(user=user)


class MeetingViewSet(viewsets.ModelViewSet):
    serializer_class = MeetingSerializer
    permission_classes = [IsAuthenticated, IsBuildingManagerOrReadOnly,CanAccessApartmentObject]

    def get_queryset(self):
        user = self.request.user
        qs = Meeting.objects.select_related('building')
        if user.is_superuser:
            return qs
        if is_building_manager(user):
            return qs.filter(building__manager=user)
        building_ids = ApartmentMembership.objects.filter(
            user = user, is_active = True
        ).values_list('apartment__building_id',flat=True)
        return qs.filter(building_id__in=building_ids)

    @action(detail=True, methods=['post'])
    def summarize(self,request,pk=None):
        meeting = self.get_object()

        transaction.on_commit(lambda: summarize_meeting_votes.delay(meeting.pk))
        return Response({'status':'queued','meeting_id':meeting.pk})


class RepairRequestViewSet(viewsets.ModelViewSet):
    serializer_class = RepairRequestSerializer
    permission_classes = [IsAuthenticated,CanAccessApartmentObject]

    def get_queryset(self):
        user = self.request.user
        qs = RepairRequest.objects.select_related('apartment','apartment__building','submitted_by')
        if user.is_superuser:
            return qs
        if is_building_manager(user):
            return qs.filter(apartment__building__manager=user)
        apt_ids = ApartmentMembership.objects.filter(
            user = user, is_active = True
        ).values_list('apartment_id',flat=True)
        return qs.filter(Q(submitted_by=user) | Q(apartment_id__in=apt_ids)).distinct()

    def perform_create(self,serializer):
        repair = serializer.save(submitted_by=self.request.user)
        transaction.on_commit(lambda: notify_repair_request_created.delay(repair.pk))


class MonthlyFeeViewSet(viewsets.ModelViewSet):
    serializer_class = MonthlyFeeSerializer
    permission_classes = [IsAuthenticated, CanAccessApartmentObject, IsBuildingManagerOrReadOnly]

    def get_queryset(self):
        user = self.request.user
        qs = MonthlyFee.objects.select_related('apartment', 'apartment__building')
        if user.is_superuser:
            return qs
        if is_building_manager(user):
            return qs.filter(apartment__building__manager=user)
        apt_ids = ApartmentMembership.objects.filter(
            user=user, is_active=True
        ).values_list('apartment_id', flat=True)
        return qs.filter(apartment_id__in=apt_ids)

    @action(detail=False, methods=['post'])
    def  check_unpaid(self, request):
        transaction.on_commit(lambda: check_unpaid_fees_summary.delay())
        return Response({'status': 'queued'})


class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated, CanAccessApartmentObject]

    def get_queryset(self):
        user = self.request.user
        qs = Payment.objects.select_related(
            'monthly_fee','monthly_fee__apartment','monthly_fee__apartment__building','recorded_by'
        )
        if user.is_superuser:
            return qs
        if is_building_manager(user):
            return qs.filter(monthly_fee__apartment__building__manager=user)
        apt_ids = ApartmentMembership.objects.filter(
            user=user, is_active=True
        ).values_list('apartment_id', flat=True)
        return qs.filter(monthly_fee__apartment_id__in=apt_ids)

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)



