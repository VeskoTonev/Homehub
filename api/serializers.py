from decimal import Decimal

from rest_framework import serializers
from buildings.models import Building, ApartmentMembership, Apartment
from fees.models import MonthlyFee, Payment
from meetings.models import Meeting
from repairs.models import RepairRequest

def _user_manages_building(user,building):
    if not user or not user.is_authenticated or building is None:
        return False
    return user.is_superuser or building.manager_id == user.id

def _user_has_active_apartment(user, apartment):
    if not user or not user.is_authenticated or apartment is None:
        return False
    return ApartmentMembership.objects.filter(
        user=user,
        apartment=apartment,
        is_active=True
    ).exists()

class BuildingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Building
        fields = ['id',"name", "address", "city", "floors_count", "manager"]
        read_only_fields = ['manager']

    def validate_floors_count(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError('The number of floors musts be a positive number')
        return value



class ApartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Apartment
        fields = ['id',"building", "apartment_number", "floors", "area",'rooms_count']

    def validate_building(self, building):
        request = self.context.get('request')
        if request and not _user_manages_building(request.user, building):
            raise serializers.ValidationError('You cannot add a new apartment to foreign buildings')
        return building

    def validate_area(self, value):
        if value is not None and value <= Decimal('0.00'):
            raise serializers.ValidationError('The area must be a positive number')
        return value


class ApartmentMembershipSerializer(serializers.ModelSerializer):
    class Meta:
        model = ApartmentMembership
        fields = ['id',"user", "apartment", "is_active"]

    def validate(self, attrs):
        request = self.context.get('request')
        apartment = attrs.get('apartment') or getattr(self.instance, 'apartment',None)
        user = attrs.get('user') or getattr(self.instance, 'user',None)
        is_active = attrs.get('is_active') or getattr(self.instance, 'is_active',None)

        if request and apartment and not _user_manages_building(request.user, apartment.building):
            raise serializers.ValidationError('Only manager can work with memberships')

        if is_active and user and apartment:
            qs = ApartmentMembership.objects.filter(
                user=user,apartment=apartment,is_active=True
            )
            if self.instance:
                qs=qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError('This user already has active membership.')

        return attrs

class MeetingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Meeting
        fields = ['id',"building",'description',"scheduled_at", "location",'status']

        def validate_building(self, building):
            request = self.context.get('request')
            if request and not _user_manages_building(request.user, building):
                raise serializers.ValidationError('You cannot control a the meetings of foreign buildings')
            return building


class RepairRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepairRequest
        fields = ['id','apartment', 'submitted_by','title', 'description', 'category','priority','status','created_at','updated_at']
        read_only_fields = ['submitted_by','created_at','updated_at']

        def validate_apartment(self, apartment):
            request = self.context.get('request')
            if not request:
                return apartment
            user = request.user
            if (
                _user_manages_building(user,apartment.building) or
                _user_has_active_apartment(user,apartment)
            ):
                return apartment
            raise serializers.ValidationError('You are not allowed to enter signals for this apartment')


class MonthlyFeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonthlyFee
        fields = ['id',"apartment",'billing_month',"amount_due", "due_date"]

        def validate_apartment(self, apartment):
            request = self.context.get('request')
            if request and not _user_manages_building(request.user, apartment.building):
                raise serializers.ValidationError('You cannot add payment to foreign buildings')
            return apartment

        def validate_amount_due(self, value):
            if value is not None and value <= Decimal('0.00'):
                raise serializers.ValidationError('The amount due must be a positive number')
            return value



class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id','monthly_fee', 'amount','paid_at', 'payment_method', 'reference_number','status','recorded_by']
        read_only_fields = ['recorded_by','status']

        def validate_amount_due(self, value):
            if value is not None and value <= Decimal('0.00'):
                raise serializers.ValidationError('The amount for payment must be a positive number')
            return value

        def validate(self, attrs):
            request = self.context.get('request')
            monthly_fee = attrs.get('monthly_fee') or getattr(self.instance, 'monthly_fee', None)

            if request and monthly_fee:
                apartment = monthly_fee.apartment
                user = request.user
                if not(
                    _user_manages_building(user, apartment.building) or
                    _user_has_active_apartment(user,apartment)
                ):
                    raise serializers.ValidationError('You are not allowed to enter payments for this apartment.')

            return attrs


