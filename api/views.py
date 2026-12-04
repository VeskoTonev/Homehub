from django.db.models import Q
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from buildings.models import Building, Apartment, ApartmentMembership
from fees.models import MonthlyFee, Payment
from meetings.models import Meeting
from repairs.models import RepairRequest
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

