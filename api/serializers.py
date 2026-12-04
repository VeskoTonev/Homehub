from rest_framework import serializers
from buildings.models import Building, ApartmentMembership, Apartment
from fees.models import MonthlyFee, Payment
from meetings.models import AgendaItem, Meeting, Vote
from repairs.models import RepairRequest

class BuildingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Building
        fields = ['id',"name", "address", "city", "floors_count", "manager"]
        read_only_fields = ['manager']


class ApartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Apartment
        fields = ['id',"building", "number", "floors", "area"]


class ApartmentMembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApartmentMembership
        fields = ['id',"user", "apartment", "is_active"]

class MeetingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meeting
        fields = ['id',"building",'description',"scheduled_at", "location",'status']


class RepairRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepairRequest
        fields = ['id','apartment', 'submitted_by','title', 'description', 'category','priority','status','created_at','updated_at']
        read_only_fields = ['submitted_by','created_at','updated_at']


class MonthlyFeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonthlyFee
        fields = ['id',"apartment",'billing_month',"amount_due", "due_date"]

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id','monthly_fee', 'amount','paid_at', 'payment_method', 'reference_number','status','recorded_by']
        read_only_fields = ['recorded_by','status']
